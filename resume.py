import spacy
import re
from PyPDF2 import PdfReader
import json

# Load spaCy English model
nlp = spacy.load("en_core_web_sm")

# A small example skill list, extend as needed
SKILLS_DB = set([
    "python", "java", "react", "machine learning", "nlp", "data analysis",
    "sql", "aws", "docker", "tensorflow", "pytorch"
])

# Regex patterns
EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
PHONE_PATTERN = re.compile(r'\+?\d[\d -]{8,}\d')

def extract_text_from_pdf(pdf_path):
    pdf_text = ""
    with open(pdf_path, "rb") as file:
        reader = PdfReader(file)
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pdf_text += text + "\n"
    return pdf_text

def extract_email(text):
    emails = EMAIL_PATTERN.findall(text)
    return emails[0] if emails else None

def extract_phone(text):
    phones = PHONE_PATTERN.findall(text)
    return phones[0] if phones else None

def extract_skills(text):
    found_skills = set()
    text_lower = text.lower()
    for skill in SKILLS_DB:
        if skill in text_lower:
            found_skills.add(skill)
    return list(found_skills)

def segment_sections(text):
    # Simple section splitter by keywords (improve with ML later)
    sections = {}
    current_section = "Header"
    sections[current_section] = ""
    for line in text.splitlines():
        lower = line.strip().lower()
        if "experience" in lower:
            current_section = "Experience"
            sections[current_section] = ""
        elif "education" in lower:
            current_section = "Education"
            sections[current_section] = ""
        elif "skills" in lower:
            current_section = "Skills"
            sections[current_section] = ""
        elif "projects" in lower:
            current_section = "Projects"
            sections[current_section] = ""
        else:
            sections[current_section] += line + "\n"
    return sections

def extract_entities_spacy(text):
    doc = nlp(text)
    entities = {
        "PERSON": [],
        "ORG": [],
        "GPE": [],
        "DATE": [],
        "TITLE": []
    }
    for ent in doc.ents:
        if ent.label_ in entities:
            entities[ent.label_].append(ent.text)
    return entities

def parse_resume(pdf_path):
    text = extract_text_from_pdf(pdf_path)

    # Extract contact info
    email = extract_email(text)
    phone = extract_phone(text)

    # Extract sections
    sections = segment_sections(text)

    # Use spaCy entities for Header section (likely personal info and summary)
    header_entities = extract_entities_spacy(sections.get("Header", ""))

    # Extract skills with keyword matching from Skills section + entire text
    skills_section_skills = extract_skills(sections.get("Skills", ""))
    overall_skills = extract_skills(text)
    skills = list(set(skills_section_skills + overall_skills))

    # Extract education & experience entities
    education_entities = extract_entities_spacy(sections.get("Education", ""))
    experience_entities = extract_entities_spacy(sections.get("Experience", ""))

    # Structure the output JSON
    parsed_data = {
        "name": header_entities.get("PERSON")[0] if header_entities.get("PERSON") else None,
        "email": email,
        "phone": phone,
        "location": header_entities.get("GPE")[0] if header_entities.get("GPE") else None,
        "skills": skills,
        "education": sections.get("Education", "").strip(),
        "experience": sections.get("Experience", "").strip(),
        "projects": sections.get("Projects", "").strip()
    }

    return parsed_data

if __name__ == "__main__":
    pdf_file_path = "resume.pdf"  # Replace with your PDF resume path
    resume_data = parse_resume(pdf_file_path)
    print(json.dumps(resume_data, indent=4))
