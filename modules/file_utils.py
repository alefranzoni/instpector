"""
This module is responsible for handling the local files.
"""
from datetime import datetime, timedelta
import json
import os
import pickle
import sys

REPORTS_PATH = 'reports/{}/data.pkl'
CACHE_PATH = 'reports/{}/cache.json'

def save_metrics(user, data):
    """Saves the scraped data and its metrics into a file."""
    os.makedirs(os.path.dirname(REPORTS_PATH.format(user)), exist_ok=True)
    with open(REPORTS_PATH.format(user), 'wb') as f:
        pickle.dump(data, f)

def get_data_from_local(user):
    """Retrieves the latest metrics obtained from the user data file."""
    if data_file_exists(user):
        with open(REPORTS_PATH.format(user), 'rb') as f:
            return pickle.load(f)
    return None

def data_file_exists(user):
    """Checks if the pkl file exists for given user."""
    return os.path.exists(REPORTS_PATH.format(user))

def _find_latest_report_user():
    """Finds the username directory under reports/ that contains a data.pkl file."""
    reports_dir = "reports"
    if not os.path.isdir(reports_dir):
        return None
    for entry in sorted(os.listdir(reports_dir)):
        if os.path.exists(REPORTS_PATH.format(entry)):
            return entry
    return None

def handle_show_report(show_report=False):
    """
    Handles the report display for the stored user, showing metrics about followers and followings.
    """
    if show_report:
        user = _find_latest_report_user()
        data = get_data_from_local(user) if user else None
        if data:
            last_update = data[0].get('last_update', '')
            try:
                formatted_date = datetime.strptime(last_update, "%Y-%m-%d %H:%M:%S.%f").strftime("%Y-%m-%d %H:%M")
            except ValueError:
                formatted_date = last_update
            metrics = data[0]['metrics']
            print(f"📅 Report for {user} ({formatted_date})")
            print(f"👥 Followings: {len(metrics['followings'])}")
            print(f"👥 Followers: {len(metrics['followers'])}")
            print("🔎 Users who don't follow you back")
            _print_enumerate_report(metrics['dont_follow_me_back'])
            print("🔎 Users who you don't follow back")
            _print_enumerate_report(metrics['dont_follow_back'])
        else:
            print("🧐 No previous information has been found, so, there's nothing to show")
        print("✅ Done, thanks for using Instpector!")
        print("🌟 Star the project on GitHub", "\n- https://github.com/alefranzoni/instpector")
        sys.exit()

def _print_enumerate_report(group):
    """Prints an enumerate list from the group given."""
    for index, user in enumerate(group):
        print(f"   {index + 1}. {user['full_name']} ({user['username']})")


def _empty_group_cache():
    return {
        "status": "fetching",
        "last_update": datetime.now().isoformat(),
        "blocked_until": None,
        "followings": {"status": "pending", "next_max_id": None, "list": []},
        "followers": {"status": "pending", "next_max_id": None, "list": []},
    }


def load_group_cache(user):
    """Loads the temporary group cache if it exists and is less than 48h old."""
    path = CACHE_PATH.format(user)
    if not os.path.exists(path):
        return _empty_group_cache()

    try:
        with open(path, 'r', encoding='utf-8') as f:
            cache = json.load(f)
        last_update = datetime.fromisoformat(cache["last_update"])
        if datetime.now() - last_update <= timedelta(hours=48):
            return cache
    except (OSError, ValueError, KeyError, TypeError):
        pass

    return _empty_group_cache()


def save_group_cache(user, cache):
    """Persists the temporary group cache to disk."""
    path = CACHE_PATH.format(user)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cache["last_update"] = datetime.now().isoformat()
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def clear_group_cache(user):
    """Removes the temporary group cache once both lists are complete."""
    path = CACHE_PATH.format(user)
    if os.path.exists(path):
        os.remove(path)
