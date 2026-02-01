document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('imageFile');
    const fileNameDiv = document.getElementById('fileName');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const previewContainer = document.getElementById('previewContainer');
    const imagePreview = document.getElementById('imagePreview');
    const loadingDiv = document.getElementById('loading');
    const errorDiv = document.getElementById('error');
    const resultsDiv = document.getElementById('results');
    const resultsList = document.getElementById('resultsList');
    const boardContainer = document.getElementById('boardContainer');
    const canvas = document.getElementById('goBoard');
    const ctx = canvas.getContext('2d');

    // Check Auth on Load
    const token = localStorage.getItem('session_token');
    if (!token) {
        window.location.href = '/static/login.html';
    } else {
        // Validate token with server (in case server restarted)
        fetch('/verify_token', {
            headers: { 'X-Token': token }
        }).then(res => {
            if (!res.ok) {
                localStorage.removeItem('session_token');
                window.location.href = '/static/login.html';
            }
        }).catch(() => {
            // If server is down, maybe do nothing or warn?
        });
    }

    // Handle File Selection
    fileInput.addEventListener('change', () => {
        const file = fileInput.files[0];
        if (file) {
            fileNameDiv.innerText = file.name;
            
            // Show preview
            const reader = new FileReader();
            reader.onload = (e) => {
                imagePreview.src = e.target.result;
                previewContainer.classList.remove('hidden');
            };
            reader.readAsDataURL(file);
            
            // Hide previous results
            resetResults();
        } else {
            fileNameDiv.innerText = '';
            previewContainer.classList.add('hidden');
        }
    });

    // Handle Analyze Button
    analyzeBtn.addEventListener('click', async () => {
        if (!fileInput.files[0]) {
            alert('Please select an image file first.');
            return;
        }

        const token = localStorage.getItem('session_token');
        if (!token) {
            window.location.href = '/static/login.html';
            return;
        }

        // UI Updates
        loadingDiv.classList.remove('hidden');
        errorDiv.classList.add('hidden');
        boardContainer.classList.add('hidden');
        resultsDiv.classList.add('hidden');

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        
        // Add Player to Move
        const nextMove = document.querySelector('input[name="nextMove"]:checked').value;
        formData.append('player', nextMove);

        try {
            const response = await fetch('/img2sgf', {
                method: 'POST',
                headers: {
                    'X-Token': token
                },
                body: formData
            });

            if (response.status === 401 || response.status === 403) {
                window.location.href = '/static/login.html';
                return;
            }

            const data = await response.json();

            if (response.ok) {
                loadingDiv.classList.add('hidden');
                resultsDiv.classList.remove('hidden');
                
                console.log("Server Response Data:", data); // DEBUG

                // Display Analysis
                if (data.analysis && data.analysis.length > 0) {
                    let html = `<h4>Top 3 Recommended ${nextMove === 'B' ? 'Black' : 'White'} Moves:</h4><ul class='analysis-list'>`;
                    data.analysis.forEach((move, index) => {
                        const winrate = (move.winrate * 100).toFixed(1);
                        const score = move.scoreLead ? move.scoreLead.toFixed(1) : "?";
                        const colors = ['#007bff', '#28a745', '#dc3545']; 
                        const color = colors[index] || '#666';
                        
                        const playerLabel = nextMove === 'B' ? 'Black' : 'White';
                        html += `<li style="border-left-color: ${color}">
                            <strong style="color: ${color}">#${index + 1}: ${move.move}</strong> 
                            (${playerLabel} WinRate: ${winrate}%, Score: ${score})<br>
                            <small class="text-muted">Visits: ${move.visits}</small>
                        </li>`;
                    });
                    html += "</ul>";
                    resultsList.innerHTML = html;
                } else {
                    resultsList.innerHTML = "No analysis available.";
                }

                // Draw board 
                if (data.sgf) {
                    boardContainer.classList.remove('hidden');
                    // Ensure we pass the array, defaulting to [] if missing
                    drawBoard(data.sgf, data.analysis || []); 
                } else {
                    resultsList.innerText = "Analysis complete, but no board data returned.";
                }

            } else {
                throw new Error(data.error || 'Failed to analyze image.');
            }
        } catch (err) {
            loadingDiv.classList.add('hidden');
            errorDiv.innerText = `Error: ${err.message}`;
            errorDiv.classList.remove('hidden');
        }
    });

    function resetResults() {
        loadingDiv.classList.add('hidden');
        errorDiv.classList.add('hidden');
        boardContainer.classList.add('hidden');
        resultsDiv.classList.add('hidden');
        resultsList.innerText = '';
        // Clear canvas if needed
        ctx.clearRect(0, 0, canvas.width, canvas.height);
    }

    function drawBoard(sgf, analysisMoves) {
        if (!analysisMoves) analysisMoves = [];
        console.log("Drawing board with analysis moves:", analysisMoves);
        // Simple SGF Parser
        const sizeMatch = sgf.match(/SZ\[(\d+)\]/);
        const size = sizeMatch ? parseInt(sizeMatch[1]) : 19;
        
        // Parse stones
        const blackStones = [];
        const whiteStones = [];
        
        // Helper to convert SGF coord "aa" to [0, 0]
        const parseCoord = (str) => {
            if (!str || str.length < 2) return null;
            const x = str.charCodeAt(0) - 97; // 'a' code is 97
            const y = str.charCodeAt(1) - 97;
            return {x, y};
        };

        // Helper to convert Move String "Q16" to {x, y}
        const parseMoveString = (moveStr) => {
            if (!moveStr || moveStr.length < 2) return null;
            moveStr = moveStr.toUpperCase();
            if (moveStr === 'PASS') return null;
            
            const colChar = moveStr.charAt(0);
            let colNum = colChar.charCodeAt(0) - 65; // A=0
            if (colChar >= 'I') colNum--; // Skip I
            
            const rowNumStr = moveStr.substring(1);
            const rowNum = parseInt(rowNumStr);
            // SGF/Board y=0 is Top.
            // Move "19" is Top. "1" is Bottom.
            // So y = 19 - rowNum
            const y = 19 - rowNum;
            const x = colNum;
            
            return {x, y};
        };

        const propRegex = /(AB|AW|B|W)((?:\[[a-z]{2}\])+)/g;
        let match;
        while ((match = propRegex.exec(sgf)) !== null) {
            const type = match[1];
            const values = match[2]; // e.g. "[aa][bb]"
            
            const coordRegex = /\[([a-z]{2})\]/g;
            let coordMatch;
            while ((coordMatch = coordRegex.exec(values)) !== null) {
                const c = parseCoord(coordMatch[1]);
                if (c) {
                    if (type === 'AB' || type === 'B') blackStones.push(c);
                    if (type === 'AW' || type === 'W') whiteStones.push(c);
                }
            }
        }

        // Draw Board
        const margin = 30; // Increased for coordinates
        const availableWidth = canvas.width - 2 * margin;
        const cellSize = availableWidth / (size - 1);
        
        // Clear
        ctx.fillStyle = "#DEB887"; // Wood color
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        // Draw Coordinates
        ctx.fillStyle = "#000";
        ctx.font = "10px Arial";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        const colLabels = "ABCDEFGHJKLMNOPQRST"; // Skip I
        
        for (let i = 0; i < size; i++) {
            const x = margin + i * cellSize;
            const y = margin + i * cellSize;

            // Top Letters
            ctx.fillText(colLabels[i], x, margin - 15);
            // Bottom Letters
            ctx.fillText(colLabels[i], x, canvas.height - margin + 15);
            
            // Left Numbers (19 down to 1)
            ctx.fillText(19 - i, margin - 15, y);
            // Right Numbers
            ctx.fillText(19 - i, canvas.width - margin + 15, y);
        }

        // Draw Grid
        ctx.beginPath();
        ctx.strokeStyle = "#000";
        ctx.lineWidth = 1;
        
        for (let i = 0; i < size; i++) {
            // Vertical lines
            ctx.moveTo(margin + i * cellSize, margin);
            ctx.lineTo(margin + i * cellSize, margin + (size - 1) * cellSize);
            
            // Horizontal lines
            ctx.moveTo(margin, margin + i * cellSize);
            ctx.lineTo(margin + (size - 1) * cellSize, margin + i * cellSize);
        }
        ctx.stroke();
        
        // Draw Star Points (for 19x19)
        if (size === 19) {
            const stars = [3, 9, 15];
            ctx.fillStyle = "#000";
            for (let x of stars) {
                for (let y of stars) {
                    ctx.beginPath();
                    ctx.arc(margin + x * cellSize, margin + y * cellSize, 3, 0, 2 * Math.PI);
                    ctx.fill();
                }
            }
        }

        // Draw Stones
        const stoneRadius = cellSize * 0.45;
        
        const drawStone = (x, y, color) => {
            ctx.beginPath();
            const cx = margin + x * cellSize;
            const cy = margin + y * cellSize;
            
            ctx.arc(cx, cy, stoneRadius, 0, 2 * Math.PI);
            
            if (color === 'black') {
                ctx.fillStyle = "#000";
                ctx.fill();
            } else {
                ctx.fillStyle = "#fff";
                ctx.fill();
                ctx.strokeStyle = "#000";
                ctx.lineWidth = 1;
                ctx.stroke();
            }
        };

        blackStones.forEach(s => drawStone(s.x, s.y, 'black'));
        whiteStones.forEach(s => drawStone(s.x, s.y, 'white'));
        
        // Draw Analysis Moves
        const moveColors = ['#007bff', '#28a745', '#dc3545']; // Blue, Green, Red
        
        console.log("Starting to draw analysis moves...", analysisMoves);

        analysisMoves.forEach((move, index) => {
            const coord = parseMoveString(move.move);
            console.log(`Processing move ${index}:`, move.move, "Parsed:", coord);

            if (!coord) {
                console.warn("Skipping invalid move:", move.move);
                return;
            }
            
            const color = moveColors[index] || '#666';
            const cx = margin + coord.x * cellSize;
            const cy = margin + coord.y * cellSize;
            
            console.log(`Drawing at: cx=${cx}, cy=${cy}, color=${color}`);

            // Draw marker circle
            ctx.beginPath();
            ctx.arc(cx, cy, stoneRadius, 0, 2 * Math.PI);
            ctx.fillStyle = color;
            ctx.fill();
            
            // Draw Number
            ctx.fillStyle = "#fff";
            ctx.font = "bold 12px Arial";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText(index + 1, cx, cy);
        });
    }
});
