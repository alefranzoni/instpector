[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![Donate][donate-shield]][donate-url]

# Instpector
**Instpector** is a simple script built with Python that will help you know who has unfollowed you, among other useful metrics about your account and followers.

## Contents
- [Requirements](#requirements)
- [Installation](#installation)
- [First time: What do I need to know?](#first-time-what-do-i-need-to-know)
  - [How do we generate a new security key?](#how-do-we-generate-a-new-security-key)
  - [Considerations](#considerations)
- [Usage](#usage)
  - [Options](#options)
  - [Running considerations](#running-considerations)
  - [Examples](#examples)
- [Disclaimer](#disclaimer)
- [Donate](#donate)

## Requirements
As mentioned above, this tool uses Python to do its job. Therefore, you need to have `Python3` ([How to install](https://www.python.org/downloads/)) and `PIP` installed. Additionally, you will also need to have installed a few more libraries.

Finally, as the list of followers/following cannot be obtained or viewed anonymously, i.e. without being logged in to Instagram, you will need to have valid credentials to log in.

## Installation
Download this project manually or clone the repo with git

```bash
git clone https://github.com/alefranzoni/instpector.git
```

Then install the required dependencies

```bash
pip install -r requirements.txt
```

`curl_cffi` is used for Instagram requests, while `requests` is used to check for new versions.

## First time: What do I need to know?
As the tool stores cookies locally to save session data, thus avoiding having to log in to your account at each run, it is imperative that this data is protected from prying eyes. To achieve this, the data is encrypted with a unique, personal key. We only need to generate it for the **first and only time** and then save it, either in the default directory or in a secure location.

### How do we generate a new security key?
To generate a new security key, it is as simple as running the script including the `-gk` parameter. This will automatically generate your personal key and store it in the `./data` folder.

```bash
# example - generate new passkey
python3 instpector.py -gk
```

### Considerations
- If we move the security key to another place, before each execution we must place it in the `./data` folder.
- If we lose the key, we can always generate a new one, but the session data previously protected with the old key will be lost.

## Usage
Just go to the project directory and run `instpector.py` with Python3. Yeah, piece of cake, right?
 
```bash
cd instpector
python3 instpector.py
```
### Options
All of the following command-line options are optional.

| Command             | Default    | Description                                      |
|---------------------|------------|--------------------------------------------------|
| `-gk`               | -    | Generate a new passkey to protect PII data       |
| `-show_report`      | -    | Show the last report generated                  |
| `-config`, `--config` | -  | Open the interactive settings menu (`settings.json`) and exit |
| `-wait_per_request` | `(1.3, 7.3)` | Minimum and maximum seconds to wait between requests (uses `settings.json` if configured, or `1.3` to `7.3` by default) |
| `-log_level`        | INFO         |Set the logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`). Case-insensitive; defaults to `INFO` if omitted or invalid |
| `-h`                | -          | Show the help message                            |

### Running considerations
- If your account has two-factor auth protection enabled, you'll be asked to input the code.

### Examples
```bash
# Simple execution
python3 instpector.py

# Run the script, generating a new password key beforehand (only needed once)
python3 instpector.py -gk

# Show the last report
python3 instpector.py -show_report

# Open the interactive configuration menu (saves to settings.json and exits)
python3 instpector.py --config

# Run with debug logging
python3 instpector.py -log_level debug

# Set the random wait between requests to a range of 2 to 10 seconds
python3 instpector.py -wait_per_request 2 10

# Decimal values and bracketed comma-separated ranges are also supported
python3 instpector.py -wait_per_request [2.3,10.5]
```

`wait_per_request` is resolved in the following priority order:
1. `-wait_per_request` CLI flag (if provided and valid).
2. `settings.json` in the project root (if it exists and has valid values).
3. Built-in default range of `1.3` to `7.3` seconds.

You can manage `settings.json` using `python3 instpector.py --config` (or `-config`). The file is local to each user and ignored by git.

## Disclaimer
It is important to note that this type of usage carries a risk of your IP or account being blocked for making too many requests in a short period of time. To avoid this type of inconvenience and to protect your account, a limit of **one query per 2 hours** has been set. Therefore, if you use the tool correctly, the probability is very low (if not zero) and you will not have any problems.

Anyway, always remember to use it at **your own risk**. The creator of this script is not responsible for any losses or problems resulting from its use.

## Donate
You can support me through [**Cafecito**](https://cafecito.app/alefranzoni) (🇦🇷) or [**PayPal**](https://www.paypal.com/donate/?hosted_button_id=9LR86UDHEKM3Q) (Worldwide). Thank you ❤️

[stars-shield]: https://img.shields.io/github/stars/alefranzoni/instpector
[stars-url]: https://github.com/alefranzoni/instpector/stargazers
[issues-shield]: https://img.shields.io/github/issues/alefranzoni/instpector
[issues-url]: https://github.com/alefranzoni/instpector/issues
[donate-shield]: https://img.shields.io/badge/$-donate-ff69b4.svg?maxAge=2592000&amp;style=flat
[donate-url]: https://github.com/alefranzoni/instpector#donate
