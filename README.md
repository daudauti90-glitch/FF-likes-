# Cybersecurity Mentor (Hinglish) - Termux Friendly

Ye repo beginner ko cybersecurity + coding me train karne ke liye banaya gaya hai, especially un learners ke liye jinke paas laptop/computer nahi hai aur jo **Termux (Android)** pe seekhna chahte hain.

## Kya milega?
- 12-week structured roadmap (beginner → advanced defensive mindset)
- Lesson 1 with concepts, hands-on tasks, quiz
- Progress tracker (score + level upgrade)
- Hinglish instructions
- Legal and safe learning focus
- Free Fire/backend bot attack defense guide + log detector tool
- Free Fire API legal usage guide + API client template

## Folder Structure
- `cyber_mentor/mentor_cli.py` → Main training CLI
- `cyber_mentor/roadmap_12_weeks.md` → Full week-wise roadmap
- `cyber_mentor/termux_setup.md` → Step-by-step Termux setup
- `cyber_mentor/free_fire_bot_protection.md` → Bot attack defense playbook
- `cyber_mentor/bot_attack_detector.py` → Access log based suspicious IP detector
- `cyber_mentor/free_fire_api_legal_guide.md` → Free Fire API legal guidance
- `cyber_mentor/legal_api_client.py` → Authorized API testing template for Termux

## Termux Setup
Detailed guide: `cyber_mentor/termux_setup.md`

Quick commands:

```bash
pkg update -y && pkg upgrade -y
pkg install python git -y
git clone <YOUR_GITHUB_REPO_URL>
cd <YOUR_REPO_NAME>
python cyber_mentor/mentor_cli.py
```

## Usage
### Learning CLI
```bash
python cyber_mentor/mentor_cli.py
```

### Bot attack log analysis
```bash
python cyber_mentor/bot_attack_detector.py --log access.log --threshold 120
```

### Legal API client template
```bash
python cyber_mentor/legal_api_client.py --base-url https://your-api.example.com --endpoint /health
```

Menu se:
1. naam set karo
2. roadmap dekho
3. lesson + tasks + quiz kholo
4. score enter karo
5. week complete mark karo
6. progress track karo

## Safety Rules
- Sirf legal labs me practice karo.
- Unauthorized systems pe test mat karo.
- Defensive learning pe focus karo.
- Offensive or illegal hacking instructions intentionally include nahi ki gayi hain.

---
Agar chaho to next step me main **Week 2-12 ke detailed daily lessons CLI me add** kar dunga.
