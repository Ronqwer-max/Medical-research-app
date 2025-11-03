// Base URL for our backend API
const API_BASE = 'http://localhost:5000/api';

let currentSelectedPaper = null;

// Search for papers
async function searchPapers() {
    const searchInput = document.getElementById('searchInput');
    const query = searchInput.value.trim();
    
    if (!query) {
        alert('Please enter a search term');
        return;
    }

    showLoading('Searching for papers...');
    
    try {
        const response = await fetch(`${API_BASE}/search`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query: query })
        });

        const data = await response.json();
        displayResults(data.results);
        
    } catch (error) {
        console.error('Error searching papers:', error);
        alert('Error searching for papers. Please make sure the backend is running on port 5000.');
    } finally {
        hideLoading();
    }
}

// Display search results
function displayResults(results) {
    const resultsSection = document.getElementById('resultsSection');
    const resultsList = document.getElementById('resultsList');
    const qaSection = document.getElementById('qaSection');
    
    resultsList.innerHTML = '';
    
    if (results.length === 0) {
        resultsList.innerHTML = '<p>No papers found. Try a different search term.</p>';
    } else {
        results.forEach(paper => {
            const paperElement = document.createElement('div');
            paperElement.className = 'paper-item';
            paperElement.innerHTML = `
                <h3>${paper.title}</h3>
                <p><strong>Authors:</strong> ${paper.authors || 'Unknown'}</p>
                <p><strong>Abstract:</strong> ${paper.abstract || 'No abstract available'}</p>
                <p><small><strong>Source:</strong> ${paper.source || 'PubMed'}</small></p>
                <div class="paper-actions">
                    <button onclick="selectPaper('${paper.id}', '${paper.title.replace(/'/g, "\\'")}', '${paper.abstract.replace(/'/g, "\\'")}')">Select Paper</button>
                    <button onclick="enhancedSummarize('${paper.id}', '${paper.title.replace(/'/g, "\\'")}', '${paper.abstract.replace(/'/g, "\\'")}')" class="secondary">AI Summary + Key Points</button>
                    <button onclick="getFullText('${paper.id}', '${paper.title.replace(/'/g, "\\'")}')" class="tertiary">Try Full Text</button>
                </div>
            `;
            resultsList.appendChild(paperElement);
        });
    }
    
    resultsSection.style.display = 'block';
    qaSection.style.display = 'block';
}

// Enhanced summarization with key points
async function enhancedSummarize(paperId, paperTitle, abstract) {
    showLoading('Generating comprehensive AI summary with key points...');
    
    try {
        const response = await fetch(`${API_BASE}/summarize`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                text: abstract,
                paper_id: paperId,
                paper_title: paperTitle
            })
        });

        const data = await response.json();
        
        // Display enhanced summary with key points
        showEnhancedSummary(data, paperTitle);
        
    } catch (error) {
        console.error('Error summarizing paper:', error);
        alert('Error generating summary. Please try again.');
    } finally {
        hideLoading();
    }
}

// Show enhanced summary with key points
function showEnhancedSummary(data, paperTitle) {
    const summaryHTML = `
        <div class="enhanced-summary">
            <h3>📄 AI Summary: ${paperTitle}</h3>
            <div class="summary-section">
                <h4>📋 Comprehensive Summary:</h4>
                <p>${data.summary}</p>
            </div>
            <div class="key-points-section">
                <h4>🎯 Key Points:</h4>
                <ul>
                    ${data.key_points.map(point => `<li>${point}</li>`).join('')}
                </ul>
            </div>
            <div class="summary-footer">
                <small><strong>Source:</strong> ${data.source}</small>
            </div>
        </div>
    `;
    
    // Create a modal dialog for the summary
    showModal(summaryHTML, 'AI Paper Summary');
}

// Try to get full text
async function getFullText(paperId, paperTitle) {
    showLoading('Searching for full text...');
    
    try {
        const response = await fetch(`${API_BASE}/get_full_text`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                paper_id: paperId,
                paper_title: paperTitle
            })
        });

        const data = await response.json();
        
        if (data.has_full_text) {
            alert(`✅ Full text available!\n\nWe found the complete paper. You can now get a much better AI summary.`);
            // Automatically summarize with full text
            enhancedSummarize(paperId, paperTitle, data.full_text);
        } else {
            alert(`ℹ️ ${data.full_text}\n\nUsing abstract for summarization.`);
        }
        
    } catch (error) {
        console.error('Error getting full text:', error);
        alert('Error searching for full text. Using abstract instead.');
    } finally {
        hideLoading();
    }
}

// Select a paper for Q&A
function selectPaper(paperId, paperTitle, paperAbstract) {
    currentSelectedPaper = {
        id: paperId,
        title: paperTitle,
        abstract: paperAbstract
    };
    
    // Update the Q&A section to show selected paper
    const qaSection = document.getElementById('qaSection');
    qaSection.innerHTML = `
        <h2>🤖 Ask AI Questions about: ${paperTitle}</h2>
        <p><strong>Selected Paper:</strong> ${paperTitle}</p>
        <input type="text" id="questionInput" placeholder="Ask a question about this paper...">
        <button onclick="askQuestion()">Ask AI</button>
        <div id="answerSection"></div>
    `;
}

// Ask a question about the selected paper
async function askQuestion() {
    const questionInput = document.getElementById('questionInput');
    const question = questionInput.value.trim();
    
    if (!currentSelectedPaper) {
        alert('Please select a paper first by clicking "Select Paper"');
        return;
    }
    
    if (!question) {
        alert('Please enter a question');
        return;
    }

    showLoading('AI is thinking...');
    
    try {
        const response = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: question,
                paper_text: currentSelectedPaper.abstract
            })
        });

        const data = await response.json();
        displayAnswer(data.answer, question);
        
    } catch (error) {
        console.error('Error asking question:', error);
        alert('Error processing your question. Please try again.');
    } finally {
        hideLoading();
    }
}

// Display the answer
function displayAnswer(answer, question) {
    const answerSection = document.getElementById('answerSection');
    answerSection.innerHTML = `
        <div class="answer">
            <h3>❓ Question: ${question}</h3>
            <p><strong>🤖 AI Answer:</strong> ${answer}</p>
        </div>
    `;
}

// Modal dialog for enhanced summaries
function showModal(content, title = '') {
    // Remove existing modal if any
    const existingModal = document.getElementById('enhancedModal');
    if (existingModal) {
        document.body.removeChild(existingModal);
    }
    
    const modal = document.createElement('div');
    modal.id = 'enhancedModal';
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.8);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 1000;
    `;
    
    modal.innerHTML = `
        <div style="
            background: white;
            padding: 30px;
            border-radius: 10px;
            max-width: 600px;
            max-height: 80vh;
            overflow-y: auto;
            position: relative;
        ">
            <button onclick="closeModal()" style="
                position: absolute;
                top: 10px;
                right: 10px;
                background: #ff4444;
                color: white;
                border: none;
                border-radius: 50%;
                width: 30px;
                height: 30px;
                cursor: pointer;
            ">X</button>
            ${title ? `<h2 style="margin-top: 0;">${title}</h2>` : ''}
            ${content}
        </div>
    `;
    
    document.body.appendChild(modal);
}

function closeModal() {
    const modal = document.getElementById('enhancedModal');
    if (modal) {
        document.body.removeChild(modal);
    }
}

// Loading indicator
function showLoading(message) {
    let loading = document.getElementById('loading');
    if (!loading) {
        loading = document.createElement('div');
        loading.id = 'loading';
        loading.style.cssText = `
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            background: rgba(0,0,0,0.8);
            color: white;
            padding: 20px;
            border-radius: 5px;
            z-index: 1000;
        `;
        document.body.appendChild(loading);
    }
    loading.innerHTML = message;
    loading.style.display = 'block';
}

function hideLoading() {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.style.display = 'none';
    }
}

// Allow pressing Enter to search
document.getElementById('searchInput').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        searchPapers();
    }
});