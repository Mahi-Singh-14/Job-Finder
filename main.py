import asyncio
import httpx
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
import logging
from dataclasses import dataclass
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
import hashlib
import re
import os
from dotenv import load_dotenv
from bs4 import BeautifulSoup
import urllib.parse

# Load environment variables
load_dotenv()

# Telegram Bot API
from telegram import Bot
from telegram.error import TelegramError

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

@dataclass
class JobPosting:
    """Data structure for job postings"""
    job_id: str
    title: str
    company: str
    location: str
    description: str
    employment_type: str
    work_arrangement: str
    experience_level: str
    salary: str
    posted_date: str
    application_url: str
    source: str
    tags: List[str]
    visa_sponsorship: bool = False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for database storage"""
        return {
            'job_id': self.job_id,
            'title': self.title,
            'company': self.company,
            'location': self.location,
            'description': self.description[:1000],
            'employment_type': self.employment_type,
            'work_arrangement': self.work_arrangement,
            'experience_level': self.experience_level,
            'salary': self.salary,
            'posted_date': self.posted_date,
            'application_url': self.application_url,
            'source': self.source,
            'tags': ','.join(self.tags),
            'visa_sponsorship': self.visa_sponsorship
        }

class Web3AIJobNotifier:
    def __init__(self, bot_token: str = None, chat_id: str = None):
        # Use environment variables or passed parameters
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")
        
        if not all([self.bot_token, self.chat_id]):
            raise ValueError("Missing required Telegram credentials. Set environment variables or pass them as parameters.")
        
        self.bot = Bot(token=self.bot_token)
        self.db_path = "web3_ai_jobs.db"
        self.scheduler = AsyncIOScheduler()
        
        # Job sites to scrape (from your list)
        self.job_sites = {
            'paradigm': {
                'name': 'Paradigm',
                'url': 'https://jobs.paradigm.xyz/',
                'type': 'web3'
            },
            'jobstash': {
                'name': 'JobStash',
                'url': 'https://jobstash.xyz/',
                'type': 'web3'
            },
            'web3career': {
                'name': 'Web3 Career',
                'url': 'https://web3.career/',
                'type': 'web3'
            },
            'arbitrum': {
                'name': 'Arbitrum Jobs',
                'url': 'https://jobs.arbitrum.io/',
                'type': 'web3'
            },
            'solana': {
                'name': 'Solana Jobs',
                'url': 'https://jobs.solana.com/',
                'type': 'web3'
            },
            'inclusivelyremote': {
                'name': 'Inclusively Remote',
                'url': 'https://inclusivelyremote.com/',
                'type': 'remote'
            },
            'cryptojobslist': {
                'name': 'Crypto Jobs List',
                'url': 'https://cryptojobslist.com/',
                'type': 'crypto'
            },
            'cryptojobslist_web3': {
                'name': 'Crypto Jobs List Web3',
                'url': 'https://cryptojobslist.com/web3',
                'type': 'crypto'
            },
            'wellfound': {
                'name': 'Wellfound (AngelList)',
                'url': 'https://wellfound.com/',
                'type': 'startup'
            },
            'cryptocurrencyjobs': {
                'name': 'Cryptocurrency Jobs',
                'url': 'https://cryptocurrencyjobs.co/web3/',
                'type': 'crypto'
            },
            # Mandatary websites to add (from your image) - Google Meet and LinkedIn removed
            'indeed': {
                'name': 'Indeed',
                'url': 'https://www.indeed.com/',
                'type': 'general_remote'
            },
            'thirdwork': {
                'name': 'Thirdwork',
                'url': 'https://www.thirdwork.xyz/jobs',
                'type': 'web3'
            },
            'laborx': {
                'name': 'LaborX',
                'url': 'https://laborx.com/vacancies',
                'type': 'web3'
            }
        }
        
        # AI/ML related keywords for filtering
        self.ai_keywords = [
            'machine learning', 'artificial intelligence', 'data science', 
            'deep learning', 'neural networks', 'computer vision', 'nlp', 
            'natural language processing', 'mlops', 'ai engineer', 
            'ml engineer', 'data scientist', 'ai research', 'robotics',
            'tensorflow', 'pytorch', 'ai developer', 'ml developer',
            'generative ai', 'llm', 'large language model', 'prompt engineering',
            'data engineer', 'ai researcher', 'ml researcher', 'computer vision engineer',
            'ai', 'ml', 'machine learning engineer', 'artificial intelligence engineer',
            'data analytics', 'predictive modeling', 'algorithms', 'statistics',
            'python data', 'r developer', 'quantitative', 'blockchain ai', 'defi analytics'
        ]
        
        # Web3/Crypto specific AI keywords
        self.web3_ai_keywords = [
            'blockchain analytics', 'defi data', 'crypto analytics', 'on-chain analysis',
            'web3 data', 'tokenomics', 'smart contract analytics', 'dao analytics',
            'nft analytics', 'yield farming', 'trading algorithms', 'crypto trading bot',
            'blockchain machine learning', 'decentralized ai', 'federated learning'
        ]

        # Frontend Developer Keywords
        self.frontend_keywords = [
            'frontend developer', 'senior frontend developer', 'front-end developer',
            'senior front-end developer', 'frontend engineer', 'senior frontend engineer',
            'front-end engineer', 'senior front-end engineer', 'web3 frontend developer',
            'fullstack developer', 'senior fullstack developer', 'senior engineer - frontend',
            'staff engineer - frontend', 'front-end engineer software engineer', 'senior software engineer',
            'react', 'angular', 'vue', 'javascript', 'typescript', 'html', 'css', 'web developer',
            'ui/ux', 'user interface', 'user experience', 'dapp', 'web3 ui'
        ]
        
        self.all_keywords = self.ai_keywords + self.web3_ai_keywords + self.frontend_keywords
        
        self.experience_levels = {
            "entry": "🌱 Entry Level",
            "junior": "🌱 Junior Level",
            "mid": "🚀 Mid Level", 
            "senior": "🎯 Senior Level",
            "lead": "👑 Lead Level",
            "principal": "⭐ Principal Level",
            "staff": "⭐ Staff Level"
        }
        
        self.work_arrangements = {
            "remote": "🏠 Remote",
            "hybrid": "🏢 Hybrid", 
            "onsite": "🏢 On-site",
            "distributed": "🌍 Distributed",
            "flexible": "🔄 Flexible"
        }
        
        self.employment_types = {
            "full-time": "💼 Full-time",
            "full time": "💼 Full-time",
            "part-time": "⏰ Part-time",
            "contract": "🤝 Contract",
            "freelance": "🤝 Freelance",
            "internship": "🎓 Internship",
            "temporary": "⏳ Temporary"
        }
        
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS web3_ai_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT UNIQUE,
                    title TEXT,
                    company TEXT,
                    location TEXT,
                    description TEXT,
                    employment_type TEXT,
                    work_arrangement TEXT,
                    experience_level TEXT,
                    salary TEXT,
                    posted_date TEXT,
                    application_url TEXT,
                    source TEXT,
                    tags TEXT,
                    visa_sponsorship BOOLEAN,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notified BOOLEAN DEFAULT 0
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS notification_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT,
                    error_message TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scraping_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    site_name TEXT,
                    scrape_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    jobs_found INTEGER,
                    success BOOLEAN,
                    error_message TEXT
                )
            ''')
            conn.commit()
    
    def generate_job_id(self, title: str, company: str, source: str) -> str:
        """Generate unique job ID from job details"""
        content = f"{title}_{company}_{source}".lower()
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    async def scrape_site(self, site_key: str, site_info: Dict) -> List[JobPosting]:
        """Scrape jobs from a specific site"""
        jobs = []
        
        try:
            logger.info(f"🔍 Scraping {site_info['name']}...")
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            
            async with httpx.AsyncClient(timeout=30.0, headers=headers, follow_redirects=True) as client:
                response = await client.get(site_info['url'])
                
                if response.status_code == 200:
                    # Parse jobs based on site type
                    if site_key == 'cryptojobslist' or site_key == 'cryptojobslist_web3':
                        jobs = await self.parse_cryptojobslist(response.text, site_info)
                    elif site_key == 'web3career':
                        jobs = await self.parse_web3career(response.text, site_info)
                    elif site_key == 'wellfound':
                        jobs = await self.parse_wellfound(response.text, site_info)
                    elif site_key == 'inclusivelyremote':
                        jobs = await self.parse_inclusivelyremote(response.text, site_info)
                    elif site_key == 'indeed': # Added Indeed parsing
                        jobs = await self.parse_indeed(response.text, site_info)
                    # Removed LinkedIn parsing call here as well
                    else:
                        # Generic parsing for other sites
                        jobs = await self.parse_generic_site(response.text, site_info)
                    
                    # Filter for AI/ML/Frontend relevant jobs
                    relevant_jobs = [job for job in jobs if self.is_job_relevant(job)]
                    
                    # Log scraping results
                    with sqlite3.connect(self.db_path) as conn:
                        cursor = conn.cursor()
                        cursor.execute('''
                            INSERT INTO scraping_log (site_name, jobs_found, success)
                            VALUES (?, ?, ?)
                        ''', (site_info['name'], len(relevant_jobs), True))
                        conn.commit()
                    
                    logger.info(f"✅ {site_info['name']}: Found {len(relevant_jobs)} relevant jobs")
                    return relevant_jobs
                    
                else:
                    logger.warning(f"⚠️ {site_info['name']}: HTTP {response.status_code}")
                    
        except Exception as e:
            logger.error(f"❌ Error scraping {site_info['name']}: {e}")
            
            # Log scraping error
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO scraping_log (site_name, jobs_found, success, error_message)
                    VALUES (?, ?, ?, ?)
                ''', (site_info['name'], 0, False, str(e)))
                conn.commit()
        
        return jobs
    
    async def parse_cryptojobslist(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Parse Crypto Jobs List website"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for job listings - adjust selectors based on actual HTML structure
        job_elements = soup.find_all(['div', 'article', 'li'], class_=lambda x: x and any(
            keyword in str(x).lower() for keyword in ['job', 'listing', 'position', 'role']
        ))
        
        for element in job_elements[:20]:  # Limit to first 20 jobs
            try:
                # Extract job details
                title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=lambda x: x and 'title' in str(x).lower())
                title = title_elem.get_text(strip=True) if title_elem else "Unknown Title"
                
                # Extract company
                company_elem = element.find(['span', 'div', 'p'], class_=lambda x: x and 'company' in str(x).lower())
                company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"
                
                # Extract URL
                link_elem = element.find('a', href=True)
                url = link_elem['href'] if link_elem else site_info['url']
                if url.startswith('/'):
                    url = urllib.parse.urljoin(site_info['url'], url)
                
                # Extract location - Force to "Remote" if not explicitly found
                location_elem = element.find(['span', 'div'], class_=lambda x: x and any(
                    keyword in str(x).lower() for keyword in ['location', 'remote', 'city']
                ))
                location = location_elem.get_text(strip=True) if location_elem else "Remote"
                location = "Remote" if "remote" in location.lower() else "Remote" # Ensure remote
                
                # Create job posting
                job = JobPosting(
                    job_id=self.generate_job_id(title, company, site_info['name']),
                    title=title,
                    company=company,
                    location=location,
                    description=element.get_text(strip=True)[:500],
                    employment_type="Full-time",
                    work_arrangement="Remote", # Always set to Remote
                    experience_level=self.extract_experience_level(title),
                    salary="Not specified",
                    posted_date=datetime.now().strftime('%Y-%m-%d'),
                    application_url=url,
                    source=site_info['name'],
                    tags=['crypto', 'web3', 'blockchain'],
                    visa_sponsorship=False
                )
                
                jobs.append(job)
                
            except Exception as e:
                logger.error(f"Error parsing job element: {e}")
                continue
        
        return jobs
    
    async def parse_web3career(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Parse Web3 Career website"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for job cards or listings
        job_elements = soup.find_all(['div', 'article'], class_=lambda x: x and any(
            keyword in str(x).lower() for keyword in ['job', 'card', 'listing', 'position']
        ))
        
        for element in job_elements[:15]:
            try:
                title_elem = element.find(['h1', 'h2', 'h3', 'a'])
                title = title_elem.get_text(strip=True) if title_elem else "Web3 Position"
                
                company_elem = element.find(['span', 'div'], string=lambda text: text and 'company' in text.lower())
                company = company_elem.get_text(strip=True) if company_elem else "Web3 Company"
                
                link_elem = element.find('a', href=True)
                url = link_elem['href'] if link_elem else site_info['url']
                if url.startswith('/'):
                    url = urllib.parse.urljoin(site_info['url'], url)
                
                job = JobPosting(
                    job_id=self.generate_job_id(title, company, site_info['name']),
                    title=title,
                    company=company,
                    location="Remote", # Always set to Remote
                    description=element.get_text(strip=True)[:500],
                    employment_type="Full-time",
                    work_arrangement="Remote",
                    experience_level=self.extract_experience_level(title),
                    salary="Competitive",
                    posted_date=datetime.now().strftime('%Y-%m-%d'),
                    application_url=url,
                    source=site_info['name'],
                    tags=['web3', 'blockchain', 'defi'],
                    visa_sponsorship=False
                )
                
                jobs.append(job)
                
            except Exception as e:
                continue
        
        return jobs
    
    async def parse_wellfound(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Parse Wellfound (AngelList) website"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Wellfound has complex JavaScript, so we look for any job-related content
        job_elements = soup.find_all(['div', 'a'], class_=lambda x: x and any(
            keyword in str(x).lower() for keyword in ['job', 'role', 'position', 'startup']
        ))
        
        for element in job_elements[:10]:
            try:
                text_content = element.get_text(strip=True)
                if len(text_content) > 20:  # Reasonable job title length
                    job = JobPosting(
                        job_id=self.generate_job_id(text_content[:50], "Startup", site_info['name']),
                        title=text_content[:100],
                        company="Startup Company",
                        location="Remote", # Always set to Remote
                        description=text_content[:500],
                        employment_type="Full-time",
                        work_arrangement="Remote",
                        experience_level="Mid",
                        salary="Equity + Competitive",
                        posted_date=datetime.now().strftime('%Y-%m-%d'),
                        application_url=site_info['url'],
                        source=site_info['name'],
                        tags=['startup', 'equity', 'innovation'],
                        visa_sponsorship=False
                    )
                    
                    jobs.append(job)
                    
            except Exception as e:
                continue
        
        return jobs
    
    async def parse_inclusivelyremote(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Parse Inclusively Remote website"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        job_elements = soup.find_all(['div', 'article'], class_=lambda x: x and 'job' in str(x).lower())
        
        for element in job_elements[:10]:
            try:
                title_elem = element.find(['h1', 'h2', 'h3'])
                title = title_elem.get_text(strip=True) if title_elem else "Remote Position"
                
                job = JobPosting(
                    job_id=self.generate_job_id(title, "Remote Company", site_info['name']),
                    title=title,
                    company="Remote-First Company",
                    location="Remote",
                    description=element.get_text(strip=True)[:500],
                    employment_type="Full-time",
                    work_arrangement="Remote",
                    experience_level=self.extract_experience_level(title),
                    salary="Competitive",
                    posted_date=datetime.now().strftime('%Y-%m-%d'),
                    application_url=site_info['url'],
                    source=site_info['name'],
                    tags=['remote', 'inclusive', 'distributed'],
                    visa_sponsorship=True
                )
                
                jobs.append(job)
                
            except Exception as e:
                continue
        
        return jobs

    async def parse_indeed(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Parse Indeed website (simplified for demonstration)"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')

        # This is a very basic example; real Indeed scraping would require more robust selectors
        # and handling of dynamic content/pagination.
        job_cards = soup.find_all('div', class_=lambda x: x and 'jobsearch-SerpJobCard' in x) 

        for card in job_cards[:10]: # Limiting to first 10 for simplicity
            try:
                title_elem = card.find('h2', class_='title').find('a')
                title = title_elem.get_text(strip=True) if title_elem else "Unknown Title"
                url = urllib.parse.urljoin(site_info['url'], title_elem.get('href', '')) if title_elem else site_info['url']

                company_elem = card.find('span', class_='company')
                company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"

                # Forcing location to Remote
                location = "Remote" 
                
                description_elem = card.find('div', class_='summary')
                description = description_elem.get_text(strip=True) if description_elem else "No description available."
                
                job = JobPosting(
                    job_id=self.generate_job_id(title, company, site_info['name']),
                    title=title,
                    company=company,
                    location=location,
                    description=description[:500],
                    employment_type="Full-time", # Defaulting
                    work_arrangement="Remote",
                    experience_level=self.extract_experience_level(title),
                    salary="Not specified",
                    posted_date=datetime.now().strftime('%Y-%m-%d'),
                    application_url=url,
                    source=site_info['name'],
                    tags=['general', 'remote'],
                    visa_sponsorship=False
                )
                jobs.append(job)
            except Exception as e:
                logger.error(f"Error parsing Indeed job card: {e}")
                continue
        return jobs

    # Removed async def parse_linkedin method

    async def parse_generic_site(self, html: str, site_info: Dict) -> List[JobPosting]:
        """Generic parser for other job sites"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for common job-related elements
        potential_jobs = soup.find_all(['div', 'article', 'li'], string=lambda text: text and any(
            keyword in text.lower() for keyword in self.all_keywords[:5]
        ))
        
        for element in potential_jobs[:5]:
            try:
                text_content = element.get_text(strip=True)
                if len(text_content) > 30:
                    job = JobPosting(
                        job_id=self.generate_job_id(text_content[:50], site_info['name'], site_info['name']),
                        title=text_content[:100],
                        company=f"{site_info['name']} Company",
                        location="Remote", # Always set to Remote
                        description=text_content[:500],
                        employment_type="Full-time",
                        work_arrangement="Remote",
                        experience_level="Mid",
                        salary="TBD",
                        posted_date=datetime.now().strftime('%Y-%m-%d'),
                        application_url=site_info['url'],
                        source=site_info['name'],
                        tags=[site_info['type']],
                        visa_sponsorship=False
                    )
                    
                    jobs.append(job)
                    
            except Exception as e:
                continue
        
        return jobs
    
    def extract_experience_level(self, title: str) -> str:
        """Extract experience level from job title"""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['senior', 'sr.', 'lead', 'principal', 'staff']):
            return "Senior"
        elif any(word in title_lower for word in ['junior', 'jr.', 'entry', 'associate', 'intern']):
            return "Entry"
        else:
            return "Mid"
    
    def is_job_relevant(self, job: JobPosting) -> bool:
        """Check if job is relevant to AI/ML or Frontend Development"""
        text_to_check = f"{job.title} {job.description}".lower()
        
        # Check for AI/ML or Frontend keywords
        return any(keyword in text_to_check for keyword in self.all_keywords)
    
    def format_job_message(self, job: JobPosting) -> str:
        """Format job posting into beautiful Telegram message"""
        
        # Emojis based on job source
        source_emojis = {
            'crypto': '₿',
            'web3': '🌐',
            'blockchain': '⛓️',
            'startup': '🚀',
            'remote': '🏠',
            'general_remote': '🌍'
        }
        
        source_emoji = "💼"
        for tag in job.tags:
            if tag in source_emojis:
                source_emoji = source_emojis[tag]
                break
        
        location_emoji = "🌍" if "remote" in job.location.lower() else "📍"
        salary_emoji = "💰" if job.salary not in ["Not specified", "TBD"] else "💼"
        visa_emoji = "🛂" if job.visa_sponsorship else ""
        
        # Format experience level
        exp_level = self.experience_levels.get(job.experience_level.lower(), f"📈 {job.experience_level}")
        
        # Format work arrangement
        work_arr = self.work_arrangements.get(job.work_arrangement.lower(), f"🏢 {job.work_arrangement}")
        
        # Format employment type
        emp_type = self.employment_types.get(job.employment_type.lower(), f"💼 {job.employment_type}")
        
        # Clean description
        description = self.clean_description(job.description)
        
        # Format tags
        tag_emojis = " ".join([f"#{tag}" for tag in job.tags[:3]])
        
        # Build the message
        message = f"""{source_emoji} **NEW WEB3/AI/FRONTEND OPPORTUNITY** 🚀

**🎯 {job.title}**
🏢 **{job.company}**
{location_emoji} **{job.location}**

**📋 Job Details:**
{exp_level}
{work_arr}
{emp_type}
{salary_emoji} **Salary:** {job.salary}
📅 **Posted:** {job.posted_date}
🌐 **Source:** {job.source}

{visa_emoji}{"🛂 **Visa Sponsorship Available**" if job.visa_sponsorship else ""}

**📝 Description:**
{description}

**🏷️ Tags:** {tag_emojis}

**🔗 Quick Actions:**
• [📝 **APPLY NOW**]({job.application_url})
• 📋 Save this opportunity
• 🔄 Share with network

**💡 Web3/AI/Frontend Tips:**
• Highlight blockchain + AI/Frontend experience
• Showcase DeFi/crypto analytics or DApp UI projects
• Mention experience with decentralized systems or modern web frameworks
• Prepare to discuss tokenomics, smart contracts, or web performance

---
⚡ **Web3 x AI x Frontend is the future!** Apply now!
🔔 **Job ID:** `{job.job_id}`"""

        return message
    
    def clean_description(self, description: str, max_length: int = 300) -> str:
        """Clean and format job description"""
        if not description:
            return "Exciting opportunity in Web3, AI, and Frontend space."
        
        # Remove HTML tags and extra whitespace
        description = re.sub(r'<[^>]+>', '', description)
        description = re.sub(r'\s+', ' ', description).strip()
        
        # Truncate if too long
        if len(description) > max_length:
            description = description[:max_length].rsplit(' ', 1)[0] + "..."
        
        return description
    
    async def save_job(self, job: JobPosting) -> bool:
        """Save job to database if not exists"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check if job already exists
                cursor.execute('SELECT id FROM web3_ai_jobs WHERE job_id = ?', (job.job_id,))
                if cursor.fetchone():
                    return False  # Job already exists
                
                # Insert new job
                job_dict = job.to_dict()
                columns = ', '.join(job_dict.keys())
                placeholders = ', '.join(['?' for _ in job_dict])
                
                cursor.execute(
                    f'INSERT INTO web3_ai_jobs ({columns}) VALUES ({placeholders})',
                    list(job_dict.values())
                )
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving job: {e}")
            return False
    
    async def send_job_notification(self, job: JobPosting) -> bool:
        """Send job notification to Telegram"""
        try:
            message = self.format_job_message(job)
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown',
                disable_web_page_preview=False
            )
            
            # Log successful notification
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO notification_log (job_id, status) 
                    VALUES (?, ?)
                ''', (job.job_id, 'sent'))
                
                # Mark job as notified
                cursor.execute('''
                    UPDATE web3_ai_jobs SET notified = 1 WHERE job_id = ?
                ''', (job.job_id,))
                conn.commit()
            
            logger.info(f"📱 Sent notification: {job.title} at {job.company}")
            return True
            
        except TelegramError as e:
            logger.error(f"Telegram error: {e}")
            return False
        except Exception as e:
            logger.error(f"Error sending notification: {e}")
            return False
    
    async def scrape_all_sites(self) -> List[JobPosting]:
        """Scrape all job sites for AI/ML/Frontend positions"""
        all_jobs = []
        
        for site_key, site_info in self.job_sites.items():
            try:
                jobs = await self.scrape_site(site_key, site_info)
                all_jobs.extend(jobs)
                
                # Delay between sites to be respectful
                await asyncio.sleep(3)
                
            except Exception as e:
                logger.error(f"Error scraping {site_info['name']}: {e}")
                continue
        
        # Remove duplicates based on job_id
        unique_jobs = {}
        for job in all_jobs:
            if job.job_id not in unique_jobs:
                unique_jobs[job.job_id] = job
        
        result = list(unique_jobs.values())
        logger.info(f"✅ Total unique Web3/AI/Frontend jobs found: {len(result)}")
        return result
    
    async def check_and_notify_new_jobs(self):
        """Check for new Web3/AI/Frontend jobs and send notifications"""
        logger.info("🔍 Checking Web3/AI/Frontend job sites...")
        
        try:
            # Scrape all sites
            jobs = await self.scrape_all_sites()
            new_jobs_count = 0
            
            for job in jobs:
                # Save job if it's new
                if await self.save_job(job):
                    # Send notification
                    if await self.send_job_notification(job):
                        new_jobs_count += 1
                        
                        # Add delay to avoid hitting Telegram limits
                        await asyncio.sleep(2)
            
            if new_jobs_count > 0:
                # Send summary message
                summary = f"""📊 **WEB3/AI/FRONTEND JOB SEARCH SUMMARY**

🎯 **New Jobs Found:** {new_jobs_count}
🔍 **Total Jobs Checked:** {len(jobs)}
⏰ **Search Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🌐 **Sources:** {len(self.job_sites)} specialized Web3/AI/Frontend sites

⚡ **The future of AI x Web3 x Frontend awaits!**"""
                
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=summary,
                    parse_mode='Markdown'
                )
            else:
                logger.info("No new Web3/AI/Frontend jobs found")
                
        except Exception as e:
            logger.error(f"Error in job checking process: {e}")
            
            # Send error notification
            error_message = f"""❌ **Web3/AI/Frontend Job Search Error**

🚨 **Error occurred while checking for new jobs:**
`{str(e)}`

⏰ **Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🔧 **Will retry at next scheduled check.**"""
            
            try:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=error_message,
                    parse_mode='Markdown'
                )
            except:
                pass
    
    async def send_daily_summary(self):
        """Send daily summary of Web3/AI/Frontend job market"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get stats for last 24 hours
                cursor.execute('''
                    SELECT COUNT(*) FROM web3_ai_jobs 
                    WHERE created_at > datetime('now', '-1 day')
                ''')
                new_jobs_24h = cursor.fetchone()[0]
                
                # Get top sources
                cursor.execute('''
                    SELECT source, COUNT(*) as job_count
                    FROM web3_ai_jobs 
                    WHERE created_at > datetime('now', '-7 days')
                    GROUP BY source
                    ORDER BY job_count DESC
                    LIMIT 5
                ''')
                top_sources = cursor.fetchall()
                
                # Get scraping success rates
                cursor.execute('''
                    SELECT site_name, COUNT(*) as attempts,
                                SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successes
                    FROM scraping_log 
                    WHERE scrape_time > datetime('now', '-7 days')
                    GROUP BY site_name
                ''')
                scraping_stats = cursor.fetchall()
            
            # Format summary
            summary = f"""📈 **DAILY WEB3/AI/FRONTEND JOB MARKET SUMMARY**

📅 **Last 24 Hours:**
🆕 New Web3/AI/Frontend jobs: {new_jobs_24h}

🌐 **Top Job Sources (Last 7 days):**
"""
            
            for source, count in top_sources:
                summary += f"• {source}: {count} positions\n"
            
            summary += f"\n🔧 **System Health:**\n"
            for site, attempts, successes in scraping_stats:
                success_rate = (successes / attempts * 100) if attempts > 0 else 0
                summary += f"• {site}: {success_rate:.1f}% success rate\n"
            
            summary += f"\n💡 **Web3/AI/Frontend Market Insights:**\n"
            summary += f"• Blockchain + AI + Frontend convergence accelerating\n"
            summary += f"• DeFi analytics and DApp UI/UX roles increasing\n"
            summary += f"• Remote-first Web3 companies growing\n"
            summary += f"• Early-stage opportunities abundant\n\n"
            summary += f"⚡ **Shape the future of decentralized AI and web experiences!**"
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=summary,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
    
    def start_scheduler(self):
        """Start job checking scheduler"""
        try:
            # Check for jobs every 3 hours (less frequent due to web scraping)
            self.scheduler.add_job(
                self.check_and_notify_new_jobs,
                trigger=IntervalTrigger(hours=3),
                id='web3_job_check',
                replace_existing=True
            )
            
            # Send daily summary at 9 AM
            self.scheduler.add_job(
                self.send_daily_summary,
                trigger='cron',
                hour=9,
                minute=0,
                id='daily_summary',
                replace_existing=True
            )
            
            self.scheduler.start()
            logger.info("📅 Web3/AI/Frontend job scheduler started")
            logger.info("⏰ Checking for new jobs every 3 hours")
            logger.info("📊 Daily summary at 9:00 AM")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
    
    async def send_startup_message(self):
        """Send startup notification"""
        startup_message = f"""⚡ **WEB3/AI/FRONTEND JOB NOTIFIER STARTED** 🚀

✅ **System Status:** Online and monitoring
🌐 **Specialized Sources:** {len(self.job_sites)} Web3/AI/Frontend job sites
🔍 **Focus:** AI/ML & Frontend roles in crypto, blockchain, and Web3
⏰ **Check Frequency:** Every 3 hours
📊 **Daily Summary:** 9:00 AM

🎯 **Monitoring Sites:**
• Crypto Jobs List & Web3 section
• Web3 Career & Paradigm Jobs  
• Arbitrum & Solana Jobs
• Wellfound (AngelList) startups
• Inclusively Remote positions
• Indeed
• Thirdwork & LaborX

🔔 **You'll receive notifications for:**
• AI/ML roles in DeFi protocols
• Blockchain analytics positions
• Web3 data science opportunities
• Crypto trading algorithm jobs
• Decentralized AI research roles
• Frontend Developer roles in Web3 projects
• Senior Frontend Engineer positions
• Fullstack Developer roles with a frontend focus

🚀 **Ready to join the Web3/AI/Frontend revolution!**

---
🔍 **First scan starting now...**"""
        
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=startup_message,
                parse_mode='Markdown'
            )
            
            # Run initial job check
            await self.check_and_notify_new_jobs()
            
        except Exception as e:
            logger.error(f"Error sending startup message: {e}")
    
    async def run(self):
        """Start the Web3/AI/Frontend job notifier system"""
        logger.info("🚀 Starting Web3/AI/Frontend Job Notifier System...")
        
        # Start scheduler
        self.start_scheduler()
        
        # Send startup message and run initial check
        await self.send_startup_message()
        
        try:
            # Keep the program running
            while True:
                await asyncio.sleep(60)
                
        except KeyboardInterrupt:
            logger.info("👋 Shutting down Web3/AI/Frontend job notifier...")
            self.scheduler.shutdown()

# Configuration functions
async def load_config():
    """Load configuration from environment or file"""
    # Try environment variables first
    env_config = {
        'telegram_bot_token': os.getenv('TELEGRAM_BOT_TOKEN'),
        'telegram_chat_id': os.getenv('TELEGRAM_CHAT_ID')
    }
    
    if all(env_config.values()):
        return env_config
    
    # Try config file
    try:
        with open('web3_job_config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        return None

def main():
    """Main function"""
    async def run_notifier():
        try:
            config = await load_config()
            
            if not config:
                print("\n❌ Configuration not found!")
                print("\n📝 Create 'web3_job_config.json' with:")
                print("""{
    "telegram_bot_token": "YOUR_BOT_TOKEN",
    "telegram_chat_id": "YOUR_CHAT_ID"
}""")
                print("\n🤖 Get bot token from: @BotFather")
                print("💬 Get chat ID from: @userinfobot")
                return
            
            required_fields = ['telegram_bot_token', 'telegram_chat_id']
            missing_fields = [field for field in required_fields if not config.get(field)]
            
            if missing_fields:
                print(f"\n❌ Missing: {', '.join(missing_fields)}")
                return
            
            # Create and run the notifier
            notifier = Web3AIJobNotifier(
                bot_token=config['telegram_bot_token'],
                chat_id=config['telegram_chat_id']
            )
            
            print("🚀 Starting Web3/AI/Frontend job monitoring...")
            await notifier.run()
            
        except ValueError as e:
            print(f"\n❌ Configuration error: {e}")
        except Exception as e:
            logger.error(f"Error in main: {e}")
            print(f"\n❌ Error: {e}")
    
    try:
        asyncio.run(run_notifier())
    except KeyboardInterrupt:
        print("\n👋 Web3/AI/Frontend job notifier stopped")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")

if __name__ == "__main__":
    main()