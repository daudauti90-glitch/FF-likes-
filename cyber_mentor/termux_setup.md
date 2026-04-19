# Termux Setup Guide (Android)

## 1) Install Termux
- Prefer F-Droid version for latest updates.

## 2) Initial setup
```bash
pkg update -y && pkg upgrade -y
pkg install python git -y
```

## 3) Clone your GitHub repo
```bash
git clone <YOUR_GITHUB_REPO_URL>
cd <YOUR_REPO_NAME>
```

## 4) Run mentor app
```bash
python cyber_mentor/mentor_cli.py
```

## 5) Optional: shortcut command
```bash
echo "alias cybermentor='python ~/$(basename $PWD)/cyber_mentor/mentor_cli.py'" >> ~/.bashrc
source ~/.bashrc
```

## 6) Troubleshooting
- `python: not found` → `pkg install python -y`
- Permission issue in storage:
```bash
termux-setup-storage
```
- Repo update later:
```bash
git pull
```

## 7) Safe Lab Reminder
- Sirf legal labs pe practice karo.
- Unauthorized system pe scan/test mat karo.
