# 🚀 Web3/AI/Frontend Job Notifier

A powerful automated job monitoring system that scrapes specialized Web3, AI/ML, and Frontend Developer positions from multiple job boards and sends real-time notifications to Telegram.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

## ✨ Features

### 🎯 Smart Job Matching
- **AI/ML Focus**: Machine Learning, Data Science, Computer Vision, NLP, Deep Learning
- **Web3 Specialization**: Blockchain Analytics, DeFi, Smart Contracts, DAO Analytics
- **Frontend Development**: React, Vue, Angular, TypeScript, DApp UI/UX
- **Intelligent Filtering**: Automatically filters jobs based on 50+ relevant keywords

### 🌐 Multi-Platform Scraping
Monitors **13 specialized job boards**:

**Web3 & Crypto:**
- Crypto Jobs List (+ Web3 section)
- Web3 Career
- Paradigm Jobs
- Arbitrum Jobs
- Solana Jobs
- Thirdwork
- LaborX
- Cryptocurrency Jobs

**General & Remote:**
- Wellfound (AngelList)
- Inclusively Remote
- Indeed

### 📱 Real-Time Telegram Notifications
- Beautiful formatted job cards with emojis
- Direct application links
- Job details: salary, location, experience level
- Work arrangement (Remote/Hybrid/On-site)
- Visa sponsorship information
- Daily market summaries

### 🗄️ Database Management
- SQLite database for job tracking
- Duplicate detection
- Notification logging
- Scraping success metrics
- Historical job data

### ⏰ Automated Scheduling
- Checks for new jobs every **3 hours**
- Daily summary reports at **9:00 AM**
- Configurable intervals
- Error handling and retry logic

## 📋 Requirements

### System Requirements
- Python 3.8 or higher
- Internet connection
- Telegram account

### Python Dependencies
```
asyncio
httpx
sqlite3
apscheduler
python-telegram-bot
beautifulsoup4
python-dotenv
```

## 🔧 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/web3-ai-job-notifier.git
cd web3-ai-job-notifier
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install httpx python-telegram-bot apscheduler beautifulsoup4 python-dotenv
```

### 3. Set Up Telegram Bot

#### Create a Telegram Bot
1. Open Telegram and search for **@BotFather**
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Save the **Bot Token** (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

#### Get Your Chat ID
1. Search for **@userinfobot** on Telegram
2. Start a conversation
3. It will reply with your **Chat ID** (a number like: `123456789`)

### 4. Configure the Bot

#### Option A: Using Environment Variables (Recommended)
Create a `.env` file in the project directory:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

#### Option B: Using Configuration File
Create `web3_job_config.json`:
```json
{
    "telegram_bot_token": "YOUR_BOT_TOKEN",
    "telegram_chat_id": "YOUR_CHAT_ID"
}
```

## 🚀 Usage

### Start the Notifier
```bash
python web3_ai_job_notifier.py
```

### What Happens Next
1. ✅ System initializes and connects to Telegram
2. 📊 Database is created/updated
3. 🔍 Initial job search across all platforms
4. 📱 You receive a startup message on Telegram
5. ⏰ Scheduler begins checking every 3 hours
6. 🌅 Daily summaries sent at 9:00 AM

### Stopping the Notifier
Press `Ctrl+C` to gracefully shutdown the system.

## 📊 Database Schema

### Tables

#### `web3_ai_jobs`
Stores all discovered job postings:
- `job_id`: Unique identifier (MD5 hash)
- `title`: Job title
- `company`: Company name
- `location`: Job location (usually Remote)
- `description`: Job description (truncated)
- `employment_type`: Full-time, Part-time, Contract, etc.
- `work_arrangement`: Remote, Hybrid, On-site
- `experience_level`: Entry, Mid, Senior, etc.
- `salary`: Salary information
- `posted_date`: When job was posted
- `application_url`: Direct application link
- `source`: Job board name
- `tags`: Relevant tags
- `visa_sponsorship`: Boolean
- `notified`: Whether notification was sent

#### `notification_log`
Tracks all sent notifications:
- `job_id`: Reference to job
- `sent_at`: Timestamp
- `status`: Success/failure status
- `error_message`: Error details if failed

#### `scraping_log`
Monitors scraping performance:
- `site_name`: Job board name
- `scrape_time`: When scraping occurred
- `jobs_found`: Number of jobs found
- `success`: Boolean status
- `error_message`: Error details if failed

## 🎨 Notification Format

Each job notification includes:

```
₿ NEW WEB3/AI/FRONTEND OPPORTUNITY 🚀

🎯 Senior Machine Learning Engineer
🏢 Awesome Web3 Company
🌍 Remote

📋 Job Details:
🎯 Senior Level
🏠 Remote
💼 Full-time
💰 Salary: $150k - $200k
📅 Posted: 2025-01-15
🌐 Source: Crypto Jobs List

📝 Description:
Join our team building cutting-edge AI solutions for DeFi...

🏷️ Tags: #crypto #web3 #ai

🔗 Quick Actions:
• 📝 APPLY NOW
• 📋 Save this opportunity
• 🔄 Share with network

💡 Web3/AI/Frontend Tips:
• Highlight blockchain + AI experience
• Showcase DeFi/crypto analytics projects
• Mention experience with decentralized systems

---
⚡ Web3 x AI x Frontend is the future! Apply now!
🔔 Job ID: abc123def456
```

## 🔍 Keyword Filtering

### AI/ML Keywords
- Machine Learning, Artificial Intelligence, Data Science
- Deep Learning, Neural Networks, Computer Vision, NLP
- TensorFlow, PyTorch, MLOps
- Generative AI, LLM, Prompt Engineering
- Data Engineer, Quantitative Analysis

### Web3/Crypto Keywords
- Blockchain Analytics, DeFi Data, Crypto Analytics
- On-chain Analysis, Smart Contract Analytics
- DAO Analytics, NFT Analytics
- Tokenomics, Yield Farming
- Trading Algorithms, Crypto Trading Bot

### Frontend Keywords
- Frontend Developer, Frontend Engineer
- React, Angular, Vue, TypeScript
- JavaScript, HTML, CSS
- UI/UX, User Interface, User Experience
- DApp, Web3 UI, Fullstack Developer

## ⚙️ Configuration

### Adjusting Check Frequency
Edit the scheduler interval in the code:
```python
# Check every 3 hours (default)
self.scheduler.add_job(
    self.check_and_notify_new_jobs,
    trigger=IntervalTrigger(hours=3),  # Change this value
    id='web3_job_check',
    replace_existing=True
)
```

### Modifying Daily Summary Time
```python
# Daily summary at 9:00 AM (default)
self.scheduler.add_job(
    self.send_daily_summary,
    trigger='cron',
    hour=9,      # Change hour (0-23)
    minute=0,    # Change minute (0-59)
    id='daily_summary',
    replace_existing=True
)
```

### Adding Custom Keywords
Edit the keyword lists in the `__init__` method:
```python
self.ai_keywords = [
    'your_keyword_1',
    'your_keyword_2',
    # Add more keywords
]
```

### Adding New Job Sites
Add to the `job_sites` dictionary:
```python
'your_site': {
    'name': 'Your Site Name',
    'url': 'https://yoursite.com/',
    'type': 'web3'  # or 'crypto', 'remote', etc.
}
```

Then create a parser method:
```python
async def parse_your_site(self, html: str, site_info: Dict) -> List[JobPosting]:
    # Your parsing logic here
    pass
```

## 🛠️ Troubleshooting

### Bot Not Sending Messages
1. Verify bot token is correct
2. Check chat ID is correct
3. Ensure you've started a conversation with the bot
4. Check internet connection

### No Jobs Found
1. Job sites may have changed their HTML structure
2. Check scraping_log table for errors
3. Keywords might be too specific
4. Try running during peak job posting hours

### Database Errors
```bash
# Reset database (WARNING: Deletes all data)
rm web3_ai_jobs.db
python web3_ai_job_notifier.py
```

### Rate Limiting
- System includes delays between requests (3 seconds)
- Telegram notifications have 2-second delays
- If issues persist, increase delay values

## 📈 Performance Tips

1. **Optimize Keywords**: Focus on high-value terms
2. **Adjust Frequency**: Balance between freshness and API limits
3. **Monitor Logs**: Check `scraping_log` for site issues
4. **Database Maintenance**: Periodically clean old jobs
5. **Network**: Use stable internet connection

## 🤝 Contributing

Contributions are welcome! Here's how:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Ideas for Contributions
- Add more job board parsers
- Improve keyword matching algorithm
- Add filtering by salary range
- Create web dashboard
- Add email notifications
- Implement ML-based job matching

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

- This tool is for personal use and job searching purposes
- Respect job board terms of service
- Use reasonable scraping intervals
- Some sites may block automated access
- Always apply through official channels

## 🙏 Acknowledgments

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) - Telegram Bot API wrapper
- [httpx](https://www.python-httpx.org/) - HTTP client
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing
- [APScheduler](https://apscheduler.readthedocs.io/) - Job scheduling

## 📞 Support

- **Issues**: Open an issue on GitHub
- **Questions**: Start a discussion on GitHub
- **Email**: your.email@example.com

## 🗺️ Roadmap

- [ ] Add more job boards (Remote3, Crypto Careers)
- [ ] Implement advanced filtering (salary, location preferences)
- [ ] Create web dashboard for job management
- [ ] Add job application tracking
- [ ] Implement ML-based job recommendations
- [ ] Add multi-user support
- [ ] Create Docker container
- [ ] Add email notification option
- [ ] Implement job alerts by specific companies
- [ ] Add analytics and reporting features

## 📊 Stats

Current Coverage:
- 🌐 **13 Job Boards**
- 🔍 **50+ Keywords**
- 💼 **3 Job Categories** (AI/ML, Web3, Frontend)
- ⏰ **8 Checks per Day**
- 📱 **Instant Telegram Notifications**

---

**Made with ❤️ for Web3, AI, and Frontend enthusiasts**

*Star ⭐ this repository if you find it helpful!*
