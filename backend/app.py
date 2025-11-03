from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
import xml.etree.ElementTree as ET
import time
import re

# Create the Flask app
app = Flask(__name__)
CORS(app)  # This allows frontend to communicate with backend

# Free AI APIs - we'll try multiple services for better results
HUGGING_FACE_API_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-cnn"
OPENAI_COMPATIBLE_API = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-large"  # Free alternative

@app.route('/')
def home():
    return "Medical Research App Backend is running!"

@app.route('/api/search', methods=['POST'])
def search_papers():
    data = request.json
    query = data.get('query', '')
    
    # Search for real medical papers
    results = search_pubmed_papers(query)
    
    return jsonify({"results": results})

@app.route('/api/summarize', methods=['POST'])
def summarize_paper():
    """
    Enhanced AI-powered paper summarization with key points
    """
    data = request.json
    text = data.get('text', '')
    paper_id = data.get('paper_id', '')
    paper_title = data.get('paper_title', '')
    
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    try:
        # Enhanced summarization that extracts key points
        summary_data = enhanced_summarize(text, paper_title)
        
        return jsonify({
            "summary": summary_data["summary"],
            "key_points": summary_data["key_points"],
            "paper_id": paper_id,
            "source": "AI Summary"
        })
        
    except Exception as e:
        print(f"Error in summarization: {e}")
        # Fallback to simple summary
        simple_summary = create_simple_summary(text)
        return jsonify({
            "summary": simple_summary["summary"],
            "key_points": simple_summary["key_points"],
            "paper_id": paper_id,
            "source": "Simple Summary"
        })

@app.route('/api/get_full_text', methods=['POST'])
def get_full_text():
    """
    Try to get full text of paper when available
    """
    data = request.json
    paper_id = data.get('paper_id', '')
    paper_title = data.get('paper_title', '')
    
    try:
        # Try to find full text via PubMed Central (free papers)
        full_text = get_pubmed_central_text(paper_id)
        
        if full_text:
            return jsonify({
                "full_text": full_text,
                "source": "PubMed Central",
                "has_full_text": True
            })
        else:
            return jsonify({
                "full_text": f"Full text not available for: {paper_title}. Using abstract instead.",
                "source": "Abstract Only",
                "has_full_text": False
            })
            
    except Exception as e:
        print(f"Error getting full text: {e}")
        return jsonify({
            "full_text": f"Could not retrieve full text: {paper_title}",
            "source": "Error",
            "has_full_text": False
        })

def enhanced_summarize(text, title=""):
    """
    Enhanced summarization that extracts key points and provides better summaries
    """
    try:
        # Clean and prepare text
        clean_text = clean_research_text(text)
        
        # If text is long, focus on important sections
        if len(clean_text) > 1500:
            sections = extract_important_sections(clean_text)
            text_to_summarize = " ".join(sections)
        else:
            text_to_summarize = clean_text
        
        # Get AI summary
        ai_summary = get_ai_summary(text_to_summarize)
        
        # Extract key points
        key_points = extract_key_points(clean_text, title)
        
        return {
            "summary": ai_summary,
            "key_points": key_points
        }
        
    except Exception as e:
        print(f"Enhanced summarization failed: {e}")
        return create_simple_summary(text)

def get_ai_summary(text):
    """
    Use AI to generate a proper summary
    """
    try:
        # Prepare prompt for better medical paper summarization
        prompt = f"""
        Please provide a comprehensive summary of this medical research paper. 
        Focus on: main objectives, methodology, key findings, and conclusions.
        
        Paper text: {text[:2000]}
        """
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_length": 300,
                "min_length": 100,
                "do_sample": False,
                "temperature": 0.7
            }
        }
        
        response = requests.post(HUGGING_FACE_API_URL, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result[0]['generated_text']
        else:
            return create_structured_summary(text)
            
    except Exception as e:
        print(f"AI summary failed: {e}")
        return create_structured_summary(text)

def extract_key_points(text, title=""):
    """
    Extract key points from research text
    """
    key_points = []
    
    # Look for common research paper patterns
    sentences = text.split('. ')
    
    # Find sentences that likely contain key information
    for sentence in sentences:
        sentence_lower = sentence.lower()
        
        # Look for important research indicators
        if any(indicator in sentence_lower for indicator in [
            'significant', 'conclusion', 'results show', 'we found', 
            'our study', 'demonstrates', 'suggests that', 'indicates',
            'key finding', 'main result', 'important', 'notably'
        ]):
            if len(sentence) > 20:  # Avoid very short sentences
                key_points.append(sentence.strip())
        
        # Limit to 5 key points
        if len(key_points) >= 5:
            break
    
    # If no key points found, use first few meaningful sentences
    if not key_points:
        for sentence in sentences[:3]:
            if len(sentence) > 30:
                key_points.append(sentence.strip())
    
    return key_points[:5]  # Return max 5 key points

def create_structured_summary(text):
    """
    Create a structured summary when AI fails
    """
    sentences = text.split('. ')
    
    # Take first 3-5 sentences for summary
    summary_sentences = []
    for sentence in sentences:
        if len(sentence) > 20 and len(summary_sentences) < 5:
            summary_sentences.append(sentence.strip())
    
    return " ".join(summary_sentences)

def create_simple_summary(text):
    """
    Create simple summary with key points
    """
    sentences = text.split('. ')
    
    summary_sentences = []
    key_points = []
    
    for i, sentence in enumerate(sentences):
        if i < 3 and len(sentence) > 20:
            summary_sentences.append(sentence.strip())
        
        # Look for key findings in later sentences
        if i >= 3 and any(word in sentence.lower() for word in ['found', 'result', 'conclusion', 'significant']):
            if len(sentence) > 20:
                key_points.append(sentence.strip())
    
    # If no key points found, use some later sentences
    if not key_points and len(sentences) > 3:
        key_points = [s.strip() for s in sentences[3:6] if len(s) > 20]
    
    return {
        "summary": " ".join(summary_sentences),
        "key_points": key_points[:3]
    }

def clean_research_text(text):
    """
    Clean and preprocess research text
    """
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
    return text.strip()

def extract_important_sections(text):
    """
    Extract potentially important sections from longer text
    """
    sentences = text.split('. ')
    important_sentences = []
    
    # Look for sentences that contain important keywords
    important_keywords = [
        'objective', 'method', 'result', 'conclusion', 'finding',
        'significant', 'study', 'research', 'data', 'analysis'
    ]
    
    for sentence in sentences:
        if any(keyword in sentence.lower() for keyword in important_keywords):
            important_sentences.append(sentence)
    
    # If no important sentences found, use beginning and middle
    if not important_sentences:
        mid_point = len(sentences) // 2
        important_sentences = sentences[:3] + sentences[mid_point:mid_point+2]
    
    return important_sentences

def get_pubmed_central_text(paper_id):
    """
    Try to get full text from PubMed Central (free papers)
    """
    try:
        # PubMed Central API
        pmc_url = f"https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/{paper_id}/unicode"
        
        response = requests.get(pmc_url, timeout=10)
        
        if response.status_code == 200:
            # Parse the JSON response to extract text
            data = response.json()
            # Extract text from BioC format (simplified)
            text_parts = []
            for document in data.get('documents', []):
                for passage in document.get('passages', []):
                    text_parts.append(passage.get('text', ''))
            
            full_text = ' '.join(text_parts)
            if len(full_text) > 500:  # Only return if substantial text found
                return full_text
        
        return None
        
    except Exception as e:
        print(f"Error getting PMC text: {e}")
        return None

# [Keep all the existing PubMed search functions from previous version]
def search_pubmed_papers(query, max_results=10):
    # ... (keep the same function as before)
    try:
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        
        search_url = f"{base_url}esearch.fcgi"
        search_params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'json'
        }
        
        search_response = requests.get(search_url, params=search_params)
        search_data = search_response.json()
        
        paper_ids = search_data['esearchresult']['idlist']
        
        if not paper_ids:
            return []
        
        fetch_url = f"{base_url}efetch.fcgi"
        fetch_params = {
            'db': 'pubmed',
            'id': ','.join(paper_ids),
            'retmode': 'xml'
        }
        
        fetch_response = requests.get(fetch_url, params=fetch_params)
        root = ET.fromstring(fetch_response.content)
        
        papers = []
        
        for article in root.findall('.//PubmedArticle'):
            paper_info = parse_pubmed_article(article)
            if paper_info:
                papers.append(paper_info)
        
        return papers
        
    except Exception as e:
        print(f"Error searching PubMed: {e}")
        return [{
            "title": f"Sample Paper about {query}", 
            "authors": "John Doe, Jane Smith", 
            "abstract": f"This is a sample research paper about {query}.",
            "id": "sample1",
            "source": "Sample Data"
        }]

def parse_pubmed_article(article):
    # ... (keep the same function as before)
    try:
        title_elem = article.find('.//ArticleTitle')
        title = title_elem.text if title_elem is not None else "No title available"
        
        authors = []
        author_list = article.findall('.//Author')
        for author in author_list[:3]:
            last_name = author.find('LastName')
            fore_name = author.find('ForeName')
            if last_name is not None and fore_name is not None:
                authors.append(f"{fore_name.text} {last_name.text}")
        
        authors_str = ", ".join(authors) if authors else "Authors not available"
        
        abstract_elem = article.find('.//AbstractText')
        abstract = abstract_elem.text if abstract_elem is not None else "No abstract available"
        
        pmid_elem = article.find('.//PMID')
        paper_id = pmid_elem.text if pmid_elem is not None else "unknown"
        
        return {
            "title": title,
            "authors": authors_str,
            "abstract": abstract[:500] + "..." if len(abstract) > 500 else abstract,
            "id": paper_id,
            "source": "PubMed"
        }
        
    except Exception as e:
        print(f"Error parsing article: {e}")
        return None

@app.route('/api/ask', methods=['POST'])
def ask_question():
    # ... (keep the same function as before)
    data = request.json
    question = data.get('question', '')
    paper_text = data.get('paper_text', '')
    
    if not question or not paper_text:
        return jsonify({"error": "Question and paper text required"}), 400
    
    try:
        answer = simple_qa_system(question, paper_text)
        
        return jsonify({
            "answer": answer,
            "question": question
        })
        
    except Exception as e:
        print(f"Error in Q&A: {e}")
        return jsonify({
            "answer": "I'm still learning! Try asking about the main findings or methodology.",
            "question": question
        })

def simple_qa_system(question, paper_text):
    # ... (keep the same function as before)
    question_lower = question.lower()
    paper_lower = paper_text.lower()
    
    if any(word in question_lower for word in ['what', 'find', 'result', 'conclusion']):
        sentences = paper_text.split('.')
        return ". ".join(sentences[:2]) + "."
    
    elif any(word in question_lower for word in ['how', 'method', 'approach']):
        return "The methodology involves " + paper_text[:100] + "..."
    
    elif any(word in question_lower for word in ['who', 'author']):
        return "This information is available in the paper details above."
    
    else:
        return "Based on the paper: " + paper_text[:100] + "..."

@app.route('/api/test', methods=['GET'])
def test_route():
    return jsonify({"message": "Backend is working!", "status": "success"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)