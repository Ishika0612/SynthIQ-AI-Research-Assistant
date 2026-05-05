function generateResearch() {
    const topic = document.getElementById('topicInput').value;
    if (!topic) return alert("Please enter a topic!");

    // Show results screen
    document.getElementById('welcomeScreen').classList.add('hidden');
    document.getElementById('resultsScreen').classList.remove('hidden');

    // Simulate AI Processing
    document.getElementById('contentOutput').innerText = `Deep analysis for "${topic}"... AI is fetching data from academic sources and whitepapers.`;

    // Populate Table
    const header = document.getElementById('tableHeader');
    header.innerHTML = '<th>Feature</th><th>Description</th><th>Impact</th>';
    
    const body = document.getElementById('tableBody');
    body.innerHTML = `<tr><td>Market Cap</td><td>$2.5T</td><td>High</td></tr>
                      <tr><td>Growth Rate</td><td>15% YoY</td><td>Moderate</td></tr>`;

    // Critic Section
    document.getElementById('criticScore').innerText = "8.5/10";
    
    const strengths = ["Comprehensive citations", "Modern data points", "Nuanced perspective"];
    document.getElementById('strengthsList').innerHTML = strengths.map(s => `<li>${s}</li>`).join('');

    const improvements = ["Needs more historical context", "Add more visual diagrams"];
    document.getElementById('improvementsList').innerHTML = improvements.map(i => `<li>${i}</li>`).join('');
}