const analyzeBtn = document.getElementById('analyzeBtn');
const demoBtn = document.getElementById('demoBtn');
const fileA = document.getElementById('fileA');
const fileB = document.getElementById('fileB');
const statusDiv = document.getElementById('status');
const resultsDiv = document.getElementById('analysisOutput');

const dropAreaA = document.getElementById('dropAreaA');
const dropAreaB = document.getElementById('dropAreaB');

function handleFileSelect(input, dropArea) {
    const file = input.files[0];
    const messageSpan = dropArea.querySelector('.file-message');
    if (file) {
        messageSpan.textContent = file.name;
        dropArea.classList.add('has-file');
        dropArea.querySelector('.fas').className = 'fas fa-check-circle';
    } else {
        messageSpan.textContent = 'Drop Doc A here or click to upload';
        dropArea.classList.remove('has-file');
        dropArea.querySelector('.fas').className = 'fas fa-file-upload';
    }
}

fileA.addEventListener('change', () => handleFileSelect(fileA, dropAreaA));
fileB.addEventListener('change', () => handleFileSelect(fileB, dropAreaB));

dropAreaA.addEventListener('click', () => fileA.click());
dropAreaB.addEventListener('click', () => fileB.click());


function setStatus(t) {
    statusDiv.textContent = t;
}

async function analyzeWithFiles(formData) {
    setStatus('Analyzing...');
    resultsDiv.innerHTML = '';
    try {
        const resp = await fetch('http://127.0.0.1:5000/analyze', {
            method: 'POST',
            body: formData
        });
        const data = await resp.json();
        setStatus('Analysis completed.');
        renderResults(data);
    } catch (err) {
        console.error(err);
        setStatus('Error: could not reach backend. Make sure backend is running.');
    }
}

function renderResults(data) {
    resultsDiv.innerHTML = '';
    if (!data || !data.conflicts || data.conflicts.length === 0) {
        const el = document.createElement('div');
        el.className = 'no-conflicts';
        el.innerHTML = '<i class="fas fa-thumbs-up"></i> 🎉 No contradictions found. Documents are consistent!';
        resultsDiv.appendChild(el);
        return;
    }

    data.conflicts.forEach(c => {
        const card = document.createElement('div');
        card.className = 'conflict-card';
        card.innerHTML = `
            <div class="conflict-title"><i class="fas fa-exclamation-triangle"></i> Conflict Found: ${escapeHtml(c.conflict)}</div>
            <div class="conflict-meta"><strong>Doc A:</strong> ${escapeHtml(c.docA)}</div>
            <div class="conflict-meta"><strong>Doc B:</strong> ${escapeHtml(c.docB)}</div>
            <div class="conflict-meta"><em>Explanation: ${escapeHtml(c.explanation)}</em></div>
            <div class="conflict-suggestion"><strong>Suggestion:</strong> ${escapeHtml(c.suggestion)}</div>
        `;
        resultsDiv.appendChild(card);
    });
}

function escapeHtml(s) {
    if (!s) return '';
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

analyzeBtn.onclick = async () => {
    const fileAObj = fileA.files[0];
    const fileBObj = fileB.files[0];

    if (!fileAObj || !fileBObj) {
        alert('Please select both Doc A and Doc B (or use demo files).');
        return;
    }
    
    const fd = new FormData();
    fd.append('fileA', fileAObj);
    fd.append('fileB', fileBObj);

    await analyzeWithFiles(fd);
};

demoBtn.onclick = async () => {
    setStatus('Analyzing demo files...');
    resultsDiv.innerHTML = '';
    try {
        const resp = await fetch('http://127.0.0.1:5000/analyze-demo', { method: 'GET' });
        const data = await resp.json();
        setStatus('Analysis completed (demo files).');
        renderResults(data);
    } catch (err) {
        console.error(err);
        setStatus('Error: could not reach backend. Make sure backend is running.');
    }
};
