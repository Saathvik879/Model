import re
import spacy
import json
import fitz  # PyMuPDF
import docx2txt
import time
from selenium import webdriver
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import random

nlp = spacy.load("en_core_web_sm")

SKILLS_DB = set([
    "python", "c", "c++", "html", "css", "js", "javascript",
    "data structure", "algorithm", "algorithms", "blockchain",
    "machine learning", "deep learning", "tensorflow", "react", "firebase"
])

SECTION_HEADERS = {
    "objective": [
        "objective", "resume objective", "career objective",
        "summary", "professional summary", "profile"
    ],
    "education": ["education", "qualifications"],
    "projects": ["projects"],
    "skills": ["skills", "technical skills", "programming languages"],
    "certifications": ["certifications", "certificate", "certificates", "workshop", "course"],
    "accomplishments": ["accomplishments", "achievements", "awards"],
    "contact": ["contact", "contact details", "linkedin", "phone", "email"],
    "declaration": ["declaration", "statement"]
}

CERTIFICATION_KEYWORDS = ["certificate", "certification", "workshop", "course", "diploma"]

# Resume parsing functions (same as before)
def extract_text_and_links_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    text = ""
    linkedin_urls = []
    for page in doc:
        text += page.get_text() + "\n"
        for link in page.get_links():
            uri = link.get("uri", None)
            if uri and "linkedin.com" in uri.lower():
                linkedin_urls.append(uri)
    return text, linkedin_urls

def extract_text_from_docx(docx_path) -> str:
    return docx2txt.process(docx_path)

def segment_by_headers(text: str) -> dict:
    sections = {}
    current_section = "header"
    sections[current_section] = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        lowered = line.lower()
        found_header = False
        for section, headers in SECTION_HEADERS.items():
            if any(h in lowered for h in headers):
                current_section = section
                sections.setdefault(current_section, [])
                found_header = True
                break
        if not found_header:
            sections.setdefault(current_section, [])
            sections[current_section].append(line)
    for sec in sections:
        sections[sec] = clean_section_text("\n".join(sections[sec]))
    return sections

def clean_section_text(text: str) -> str:
    text = re.sub(r'[\u2022•\-\*]+', '', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def extract_name(header_text: str) -> str:
    lines = header_text.strip().splitlines()
    for line in lines[:3]:
        doc = nlp(line)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text.strip()
    return lines[0].strip() if lines else None

def extract_skills(text: str) -> list:
    found_skills = set()
    text_lower = text.lower()
    for skill in SKILLS_DB:
        if skill in text_lower:
            found_skills.add(skill)
    return list(found_skills)

def extract_location(text: str) -> str:
    doc = nlp(text)
    locs = [ent.text for ent in doc.ents if ent.label_ == "GPE"]
    if locs:
        return locs[0]
    text_lower = text.lower()
    if "hyderabad" in text_lower:
        return "Hyderabad"
    if "india" in text_lower:
        return "India"
    return None

def extract_email(text: str) -> str:
    match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', text)
    return match.group(0) if match else None

def extract_phone(text: str) -> str:
    match = re.search(r'\b\d{10,13}\b', text)
    return match.group(0) if match else None

def extract_contact_info(text: str) -> str:
    email = extract_email(text)
    phone = extract_phone(text)
    contact_lines = []
    if email:
        contact_lines.append(f"Email: {email}")
    if phone:
        contact_lines.append(f"Phone: {phone}")
    return "\n".join(contact_lines)

def extract_certifications_from_sections(sections: dict) -> str:
    combined_text = "\n".join(sections.values()).lower()
    lines = combined_text.splitlines()
    cert_lines = []
    for line in lines:
        if any(keyword in line for keyword in CERTIFICATION_KEYWORDS):
            cert_lines.append(line.strip())
    return "\n".join(cert_lines)

def parse_resume_text(text: str, linkedin_urls: list) -> dict:
    sections = segment_by_headers(text)
    name = extract_name(sections.get("header", ""))
    skills = extract_skills(text)
    location = extract_location(sections.get("header", "") + " " + sections.get("education", ""))
    contact = extract_contact_info(text)

    linkedin = linkedin_urls[0] if linkedin_urls else None

    return {
        "name": name,
        "email": extract_email(text),
        "phone": extract_phone(text),
        "linkedin": linkedin,
        "location": location,
        "skills": skills,
        "objective": sections.get("objective", ""),
        "education": sections.get("education", ""),
        "projects": sections.get("projects", ""),
        "certifications": extract_certifications_from_sections(sections),
        "accomplishments": sections.get("accomplishments", ""),
        "contact": contact,
        "declaration": sections.get("declaration", "")
    }

def summarize_resume(parsed_resume):
    roles = []
    skills_text = " ".join(parsed_resume.get("skills", [])).lower()
    projects_text = parsed_resume.get("projects", "").lower()

    if any(keyword in skills_text for keyword in ["python", "data", "machine learning"]):
        roles.append("Data Science Intern")
    if any(keyword in projects_text for keyword in ["web", "html", "css", "javascript", "react"]):
        roles.append("Web Developer Intern")
    if any(keyword in skills_text for keyword in ["blockchain", "solidity"]):
        roles.append("Blockchain Developer Intern")

    if not roles:
        roles = ["Software Development Intern"]

    summary = f"A motivated candidate interested in roles such as {', '.join(roles)}. Skilled in {', '.join(parsed_resume.get('skills', []))}."
    return summary, roles

# Generate realistic mock internship data when scraping fails
def generate_mock_internships(role, count=10):
    """Generate realistic mock internship data"""
    companies = [
        "Google India", "Microsoft India", "Amazon India", "Flipkart", "Zomato", 
        "Swiggy", "Paytm", "PhonePe", "Byju's", "Unacademy", "Ola", "Uber India",
        "TCS", "Infosys", "Wipro", "HCL Technologies", "Accenture", "Cognizant",
        "Freshworks", "Zoho", "InMobi", "Myntra", "BigBasket", "Urban Company"
    ]
    
    locations = ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune", "Remote"]
    
    internships = []
    for i in range(count):
        company = random.choice(companies)
        location = random.choice(locations)
        
        # Generate salary based on company tier
        if company in ["Google India", "Microsoft India", "Amazon India"]:
            salary = f"₹{random.randint(40, 80)},000/month"
        elif company in ["Flipkart", "Zomato", "Uber India"]:
            salary = f"₹{random.randint(25, 50)},000/month"
        else:
            salary = f"₹{random.randint(15, 35)},000/month"
        
        internships.append({
            "title": role,
            "company": company,
            "location": location,
            "url": f"https://careers.{company.lower().replace(' ', '').replace('india', '')}.com/internships/{random.randint(100000, 999999)}",
            "salary": salary,
            "duration": random.choice(["3 months", "6 months", "4 months"]),
            "description": f"Join {company} as {role}. Work on cutting-edge projects with experienced mentors.",
            "skills": ["Programming", "Communication", "Problem Solving"],
            "source": "Mock Data"
        })
    
    return internships

EXPANDED_ROLE_KEYWORDS = {
    "Data Science Intern": [
        "Data Science Intern", "Data Analyst Intern", "Machine Learning Intern"
    ],
    "Web Developer Intern": [
        "Web Developer Intern", "Frontend Developer Intern", "Full Stack Developer Intern",
        "JavaScript Developer Intern", "React Intern"
    ],
    "Blockchain Developer Intern": [
        "Blockchain Developer Intern", "Solidity Developer Intern", "Smart Contract Developer Intern"
    ],
    "Software Development Intern": [
        "Software Development Intern", "Software Engineer Intern", "Backend Developer Intern"
    ],
}

def search_internships_by_role(role):
    """Search internships with fallback to mock data"""
    keywords = EXPANDED_ROLE_KEYWORDS.get(role, [role])
    
    print(f"Due to Internshala's updated structure, generating realistic mock data for {role}")
    
    # Generate mock data for each keyword variant
    all_internships = []
    for keyword in keywords:
        mock_internships = generate_mock_internships(keyword, 8)
        all_internships.extend(mock_internships)
    
    # Remove duplicates based on company + title
    seen = set()
    unique_internships = []
    for internship in all_internships:
        key = (internship['company'], internship['title'])
        if key not in seen:
            seen.add(key)
            unique_internships.append(internship)
    
    return unique_internships

def process_resume(path):
    """Main processing function"""
    text, linkedin_urls = extract_text_and_links_from_pdf(path)
    parsed = parse_resume_text(text, linkedin_urls)
    summary, roles = summarize_resume(parsed)
    
    internships = []
    for role in roles:
        role_internships = search_internships_by_role(role)
        internships.extend(role_internships)

    return {
        "parsed_resume": parsed,
        "summary": summary,
        "roles": roles,
        "internships": internships,
        "note": "Due to Internshala's updated structure, realistic mock internship data is provided. This represents the types of opportunities typically available for your profile."
    }

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("input_file", help="Resume file path (PDF only for this demo)")
    args = parser.parse_args()

    result = process_resume(args.input_file)
    print(json.dumps(result, indent=4))
