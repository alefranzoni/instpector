import logging
import json
import random
import re
import sys
import time
import uuid
from datetime import datetime, timedelta
from getpass import getpass
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

VALID_LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

def configure_logger(log_level: Optional[str] = None) -> None:
    """Configure the root logger level from a string, defaulting to INFO if invalid."""
    normalized = log_level.strip().upper() if isinstance(log_level, str) else ""
    level = VALID_LOG_LEVELS.get(normalized, logging.INFO)
    logging.getLogger().setLevel(level)

from curl_cffi import requests
from curl_cffi.requests.exceptions import RequestException
from modules.argument_manager import ArgumentManager, ArgumentOptions
from modules.errors import AuthenticationFailException
from modules.file_utils import (
    clear_group_cache,
    get_data_from_local,
    load_group_cache,
    save_group_cache,
    save_metrics,
)
from modules.session_utils import load_cookies, save_cookies

BASE_URL = "https://www.instagram.com"
LOGIN_URL = BASE_URL + "/accounts/login/ajax/"
SECURITY_LOGIN_URL = LOGIN_URL + "two_factor/"
FRIENDSHIPS_API_URL = BASE_URL + "/api/v1/friendships/{}/{}/"
TIME_LIMIT_MESSAGE = "🚫 Execution interrupted. For safety reasons, you must wait 120 minutes before retrieving the data again"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": BASE_URL + "/",
    "X-Requested-With": "XMLHttpRequest",
}

class Instpector():
    def __init__(self, arguments: Optional[ArgumentManager] = None):
        print("🚀 The environment is getting ready...")

        self.session = requests.Session(impersonate="chrome")
        self.session.headers.update(DEFAULT_HEADERS)
        self.args = arguments
        self._user = None
        self._user_id = None
        self._password = None
        self._payload = {}
        self._auth_cookies = {}
        self._auth_headers = {}
        self._followers = []
        self._followings = []

        load_cookies(self.session)

    def close(self):
        self.session.close()

    def authenticate(self):
        try:
            if self._login_required():
                print("🔐 Account credentials is required")
                self._login()
            self.initialize_session_cookies()
            if not self._user:
                self._get_user()
            if not self._user_id:
                self._get_user_id()
        except AuthenticationFailException as e:
            self._show_error_and_exit(str(e))

    def initialize_session_cookies(self):
        cookies = self.session.cookies.get_dict()
        csrf = cookies.get("csrftoken") or cookies.get("csrf_token")
        sessionid = cookies.get("sessionid")
        ds_user_id = cookies.get("ds_user_id")
        rur = cookies.get("rur") or ""
        mid = cookies.get("mid") or ""
        ig_did = cookies.get("ig_did") or ""
        ig_nrcb = cookies.get("ig_nrcb") or "1"

        if not csrf or not sessionid or not ds_user_id:
            logger.debug("Failed to obtain essential auth cookies (csrftoken, sessionid, or ds_user_id).")
            raise AuthenticationFailException("Essential auth cookies missing; cannot set up session.")

        self._user_id = ds_user_id

        # Inject the critical cookies directly into the requests session
        domain = ".instagram.com"
        self.session.cookies.set("csrftoken", csrf, domain=domain)
        self.session.cookies.set("sessionid", sessionid, domain=domain)
        self.session.cookies.set("ds_user_id", ds_user_id, domain=domain)
        if rur:
            self.session.cookies.set("rur", rur, domain=domain)
        if mid:
            self.session.cookies.set("mid", mid, domain=domain)
        if ig_did:
            self.session.cookies.set("ig_did", ig_did, domain=domain)

        # Update the session headers with the CSRF token and IG App ID (indispensable for API calls)
        self.session.headers.update({
            "X-CSRFToken": csrf,
            "X-IG-App-ID": "936619743392459",
            "X-ASBD-ID": "359341",
        })

        # Build the auth headers dictionary for potential use in specific requests
        headers = {
            "X-CSRFToken": csrf,
            "X-IG-App-ID": "936619743392459",
            "Referer": "https://www.instagram.com/",
            "User-Agent": UA,
            "X-Requested-With": "XMLHttpRequest",
        }

        self._auth_headers = headers
        self._auth_cookies = {
            "csrftoken": csrf,
            "sessionid": sessionid,
            "ds_user_id": ds_user_id,
            "rur": rur,
            "mid": mid,
            "ig_did": ig_did,
            "ig_nrcb": ig_nrcb
        }

    def _login_required(self):
        print("🔐 Checking login status...")
        return self.session.cookies.get("csrftoken") is None

    def _login(self):
        self._ask_credentials()
        self._get_login_headers()
        if self._auth_headers:
            self._login_execute()
            return
        raise AuthenticationFailException("Failed to get login headers")

    def _ask_credentials(self):
        username = input("🔑 Enter username: ")
        print("🔑 ", end="", flush=True)
        password = getpass("Enter password: ")

        self._user = username
        self._password = password

    def _get_login_headers(self):
        try:
            response = self.session.get(BASE_URL + "/accounts/login/", timeout=10)
        except RequestException as req_exception:
            logger.debug("GET RequestException: %s", req_exception)
            return
        
        if response.history:
            logger.debug("GET redirect chain:")
            for r in response.history:
                logger.debug(" - %s -> %s", r.status_code, r.headers.get("Location"))

        cookies = response.cookies.get_dict()
        set_cookie_header = response.headers.get("Set-Cookie", "")

        self._save_auth_headers(cookies, set_cookie_header)    

    def _save_auth_headers(self, cookies, set_cookie_header=""):
        csrf = cookies.get("csrftoken") or cookies.get("csrf_token")
        mid = cookies.get("mid") or ""
        ig_did = cookies.get("ig_did") or ""
        ig_nrcb = cookies.get("ig_nrcb") or ""

        if not csrf:
            m = re.search(r"csrftoken=([^;]+)", set_cookie_header)
            if m:
                csrf = m.group(1)

        if not csrf:
            logger.debug("Failed to obtain csrftoken; the GET response did not return it.")
            self._auth_headers = {}
            return
        
        self.session.headers.update({"X-CSRFToken": csrf})
        cookie_parts = [f"csrftoken={csrf}"]
        if mid:
            cookie_parts.append(f"mid={mid}")
        if ig_did:
            cookie_parts.append(f"ig_did={ig_did}")
        if ig_nrcb:
            cookie_parts.append(f"ig_nrcb={ig_nrcb}")
        cookie_header = "; ".join(cookie_parts) + ";"
    
        headers = {
            "X-CSRFToken": csrf,
            "Cookie": cookie_header,
            "Referer": BASE_URL + "/",
            "User-Agent": UA,
            "X-Requested-With": "XMLHttpRequest",
        }

        self._auth_headers = headers
        self._auth_cookies = {"csrftoken": csrf, "mid": mid, "ig_did": ig_did, "ig_nrcb": ig_nrcb}

    def _login_execute(self):
        int_time = int(datetime.now().timestamp())
        payload = {
            'username': self._user,
            'enc_password': f'#PWD_INSTAGRAM_BROWSER:0:{int_time}:{self._password}',
            'queryParams': {},
            'optIntoOneTap': 'true' 
        }
        self._attempt_login(LOGIN_URL, payload)

    def _attempt_login(self, url, payload):
        headers = self._auth_headers or self.session.headers
        
        try:
            response = self.session.post(url, data=payload, headers=headers, timeout=10, allow_redirects=False)
        except requests.TooManyRedirects as e:
            resp = getattr(e, "response", None)
            if resp is not None and getattr(resp, "history", None):
                for r in resp.history:
                    logger.debug(" - %s -> %s", r.status_code, r.headers.get("Location"))
            raise AuthenticationFailException("Too many redirects during login POST")
        except RequestException as req_exception:
            raise AuthenticationFailException(f"POST RequestException: {req_exception}")
        
        if 300 <= response.status_code < 400:
            logger.debug("Login POST returned redirect %s -> %s", response.status_code, response.headers.get("Location"))

        try:
            data = response.json()
            self._parse_login(data)
        except (json.decoder.JSONDecodeError, AttributeError):
            raise AuthenticationFailException("Unexpected login response")

    def _parse_login(self, data):
        if data:
            if data.get("authenticated"):
                print("🔓 Successful login")
                save_cookies(self.session)
                return
            if data.get("two_factor_required") and data.get("two_factor_info"):
                print("🔐 Two factor authentication is required")
                self._login_two_factor(data.get("two_factor_info").get("two_factor_identifier"))
                return
        raise AuthenticationFailException("Login unsuccessful")

    def _login_two_factor(self, identifier):
        security_code = input("🔑 Enter the security code: ")
        payload = {
            "username": self._user,
            "verificationCode": security_code,
            "identifier": identifier
        }
        
        self._attempt_login(SECURITY_LOGIN_URL, payload)

    def _get_user(self):
        response = self.session.get(BASE_URL, timeout=10)
        username_match = re.search('"username":"(.*?)","is_supervised', str(response.content))
        if username_match:
            print("🔓 Successful login")
            self._user = username_match.group(1)
            return
        raise AuthenticationFailException("Could not retrieve your username from session")

    def _get_user_id(self):
        """Retrieves the user_id directly from the loaded cookies/session."""
        if not self._user_id:
            from_cookie = self.session.cookies.get("ds_user_id")
            if from_cookie:
                self._user_id = from_cookie
                return self._user_id
            
            from_html = self._get_user_id_from_html()
            if from_html:
                self._user_id = from_html
                return self._user_id
            
            raise AuthenticationFailException("Could not retrieve user_id from cookies or HTML")

    def _get_user_id_from_html(self):
        """Retrieves the user_id by parsing the HTML content of the user's profile page."""
        url = f"https://www.instagram.com/{self._user}/"
        response = self.session.get(url, timeout=10)
        
        if response.status_code != 200:
            raise AuthenticationFailException(f"Could not access the profile of {self._user}")
            
        html_content = response.text
        
        # Search for the pattern '"appScopedIdentity":"<digits>"' in the HTML content
        match = re.search(r'"appScopedIdentity":"([0-9]+)"', html_content)
        
        if match:
            self._user_id = match.group(1)
            print(f"👤 User ID for {self._user} is {self._user_id}")
            return self._user_id
            
        raise AuthenticationFailException("Unexpected user_id response: User ID not found in HTML")

    def get_groups(self):
        self._check_time_restriction()
        cache = load_group_cache(self._user)

        blocked_until_raw = cache.get("blocked_until")
        if blocked_until_raw:
            try:
                blocked_until = datetime.fromisoformat(blocked_until_raw)
                remaining_seconds = (blocked_until - datetime.now()).total_seconds()
                if remaining_seconds > 0:
                    remaining_mins = int(remaining_seconds // 60) + 1
                    print(f"🚫 Rate limit cooldown active. Please wait ~{remaining_mins} minute(s) before retrying.")
                    self.close()
                    sys.exit()
                cache["blocked_until"] = None
            except ValueError:
                cache["blocked_until"] = None

        print("⏳ Getting followers/followings, this may take a while...")

        if cache["followings"]["status"] == "done":
            followings = cache["followings"]["list"]
            print(f"📦 Followings loaded from cache ({len(followings)})")
        else:
            followings = self._get_group("followings", cache=cache, cache_key="followings")

        if cache["followers"]["status"] == "done":
            followers = cache["followers"]["list"]
            print(f"📦 Followers loaded from cache ({len(followers)})")
        else:
            followers = self._get_group("followers", cache=cache, cache_key="followers")
            cache["status"] = "done"
            save_group_cache(self._user, cache)

        self._followings = followings
        self._followers = followers

    def _check_time_restriction(self):
        metrics = get_data_from_local(self._user)
        if metrics:
            last_update = metrics[0]['last_update']
            date_format = "%Y-%m-%d %H:%M:%S.%f"
            last_update = datetime.strptime(last_update, date_format)
            diff = (datetime.now() - last_update).total_seconds() / 60

            if not diff >= 120:
                print(TIME_LIMIT_MESSAGE)
                print(f"🕒 Last update was on {last_update.strftime('%Y-%m-%d %H:%M')}")
                sys.exit()

    def _get_group(self, group_name, cache=None, cache_key=None):
        """Retrieves the list of the group given, resuming from partial cache if available."""
        endpoint = "followers" if group_name == "followers" else "following"
        url = FRIENDSHIPS_API_URL.format(self._user_id, endpoint)
        cache_entry = cache.get(cache_key, {}) if (cache is not None and cache_key) else {}
        data = list(cache_entry.get("list", []))
        seen_usernames = {u["username"] for u in data}
        max_id = cache_entry.get("next_max_id")
        if data:
            print(f"📦 Resuming {group_name} from partial cache ({len(data)} users)")

        max_retries = 3
        requests_since_long_sleep = 0
        checks_before_long_sleep = 10
        rate_limit_cooldown_seconds = 30
        rank_token = str(uuid.uuid4())

        while True:
            params = {
                "count": "50",
                "rank_token": rank_token,
                "search_surface": "follow_list_page",
            }
            if max_id:
                params["max_id"] = max_id

            response = None
            for attempt in range(max_retries + 1):
                try:
                    response = self.session.get(
                        url,
                        params=params,
                        headers={
                            "Accept": "application/json, */*",
                            "Sec-Fetch-Dest": "empty",
                            "Sec-Fetch-Mode": "cors",
                            "Sec-Fetch-Site": "same-origin",
                        },
                        timeout=10,
                    )
                except RequestException as e:
                    if attempt < max_retries:
                        wait_seconds = 5 * (attempt + 1)
                        print(f"⏳ Network error ({e}). Waiting {wait_seconds}s before retrying...")
                        time.sleep(wait_seconds)
                        continue
                    self._show_error_and_exit(str(e))

                if response.status_code == 429 and attempt < max_retries:
                    wait_seconds = int(response.headers.get("Retry-After", rate_limit_cooldown_seconds * (attempt + 1)))
                    print(f"⏳ Rate limit (429). Waiting {wait_seconds}s before retrying...")
                    time.sleep(wait_seconds)
                    continue
                break

            if not response.ok:
                if response.status_code == 429 and cache is not None:
                    cache["blocked_until"] = (datetime.now() + timedelta(minutes=30)).isoformat()
                    save_group_cache(self._user, cache)
                self._show_error_and_exit(f"HTTP {response.status_code}: {response.text}")

            try:
                response_json = response.json()
            except ValueError as e:
                logger.debug(
                    "Invalid JSON response (status=%s, url=%s, redirects=%s, content-type=%s): %r",
                    response.status_code,
                    response.url,
                    len(response.history),
                    response.headers.get("Content-Type"),
                    response.text[:300],
                )
                self._show_error_and_exit(f"Invalid JSON response: {e}")

            if "users" not in response_json:
                self._show_error_and_exit(f"Unexpected response: {response_json}")

            users = response_json["users"]
            for user in users:
                if user["username"] not in seen_usernames:
                    seen_usernames.add(user["username"])
                    data.append({
                        "username": user["username"],
                        "full_name": user["full_name"],
                    })

            next_max_id = response_json.get("next_max_id")
            has_more = bool(next_max_id) and response_json.get("has_more") is not False
            is_finished = not has_more or len(users) == 0 or next_max_id == max_id

            if cache is not None and cache_key:
                cache[cache_key] = {
                    "status": "done" if is_finished else "partial",
                    "next_max_id": None if is_finished else next_max_id,
                    "list": data,
                }
                save_group_cache(self._user, cache)

            if is_finished:
                break

            max_id = next_max_id

            # Pacing: configurable random jitter + longer safety sleep every 10 requests
            wait_range = self.args.get(ArgumentOptions.WAIT_PER_REQUEST) if self.args else (1.3, 7.3)
            time.sleep(random.uniform(*wait_range))
            requests_since_long_sleep += 1
            if requests_since_long_sleep >= checks_before_long_sleep:
                requests_since_long_sleep = 0
                long_sleep = max(5.0, 10.0 + random.uniform(-5.0, 5.0))
                print(f"😴 Safety pause ({long_sleep:.1f}s) to avoid rate limits...")
                time.sleep(long_sleep)

        print(f"👥 {group_name.capitalize()} fetched successfully ({len(data)})")
        return data

    def show_metrics(self):
        print("📊 Almost done! Doing some maths...")

        followings = self._followings
        followers = self._followers
        dont_follow_me_back = [following for following in followings if not any(follower['username'] == following['username'] for follower in followers)]
        dont_follow_back = [follower for follower in followers if not any(following['username'] == follower['username'] for following in followings)]

        if len(dont_follow_me_back) == 0:
            print("🤩 Congratulations, everyone follows you!")
        else:
            print("🔎 Users who don't follow you back")
            for index, user in enumerate(dont_follow_me_back):
                print(f"   {index + 1}. {user['full_name']} ({user['username']})")

        self._save_metrics(followers, followings, dont_follow_me_back, dont_follow_back)

    def _save_metrics(self, followers, followings, dont_follow_me_back, dont_follow_back):
        data_to_save = []
        metrics = {
            "followings": followings,
            "followers": followers,
            "dont_follow_me_back": dont_follow_me_back,
            "dont_follow_back": dont_follow_back
        }
        data_to_save.append({"metrics": metrics, "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")})
        save_metrics(self._user, data_to_save)
        clear_group_cache(self._user)

    def _show_error_and_exit(self, message):
        print(f"😵 Oops! An error has occurred and the execution has been cancelled\n{message}")
        self.close()
        sys.exit()
