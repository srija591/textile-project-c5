document.addEventListener('DOMContentLoaded', () => {
    const navItems = document.querySelectorAll('.nav-links li');
    const sliderContainer = document.getElementById('slider');
    const pages = document.querySelectorAll('.slide-page');

    window.navTo = function(targetIndex) {
        // Remove active class from all
        navItems.forEach(nav => nav.classList.remove('active'));
        
        // Add active class to clicked (if we trigger via button)
        navItems.forEach(nav => {
            if(parseInt(nav.getAttribute('data-target')) === targetIndex) {
                nav.classList.add('active');
            }
        });

        // Translate the container
        sliderContainer.style.transform = `translateX(-${targetIndex * 100}vw)`;
        updateAnimations(targetIndex);
    }

    // Initial State Setup
    updateAnimations(0);

    // Navigation Click Handling
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const targetIndex = parseInt(item.getAttribute('data-target'), 10);
            window.navTo(targetIndex);
        });
    });

    function updateAnimations(activeIndex) {
        pages.forEach((page, index) => {
            if (index === activeIndex) {
                setTimeout(() => {
                    page.classList.add('slide-active');
                }, 300);
            } else {
                page.classList.remove('slide-active');
            }
        });
    }

    // --- File Upload & API Logic ---
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-upload');
    const analyzeBtn = document.getElementById('analyze-btn');
    const loadingSpinner = document.getElementById('loading-spinner');
    
    let selectedFile = null;

    if (dropZone) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
        });

        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }

        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
        });

        dropZone.addEventListener('drop', (e) => {
            handleFiles(e.dataTransfer.files);
        }, false);
        
        fileInput.addEventListener('change', (e) => {
            handleFiles(e.target.files);
        });

        function handleFiles(files) {
            if (files.length > 0) {
                selectedFile = files[0];
                
                // Show preview
                if (selectedFile.type.startsWith('image/')) {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const previewContainer = document.getElementById('preview-container');
                        previewContainer.innerHTML = `<img src="${e.target.result}" style="width: 150px; height: 150px; object-fit: cover; border-radius: 12px; margin-bottom: 1rem;" />`;
                    }
                    reader.readAsDataURL(selectedFile);
                }

                document.getElementById('upload-title').textContent = selectedFile.name;
                document.getElementById('upload-desc').textContent = "Ready for analysis";
            }
        }
    }
    
    // Analyze Button Click
    analyzeBtn.addEventListener('click', async () => {
        if (!selectedFile) {
            alert("Please upload a textile image first.");
            return;
        }

        // UI Loading State
        analyzeBtn.style.display = 'none';
        loadingSpinner.style.display = 'block';

        const formData = new FormData();
        formData.append("file", selectedFile);

        try {
            // POST to FastAPI server
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });

            if(!response.ok) {
                throw new Error("API Request failed.");
            }

            const data = await response.json();
            
            // Render Results
            renderResults(data);
            
            // Navigate to Results Page (Page 3 is index 2)
            window.navTo(2);

        } catch (error) {
            console.error("Analysis Error:", error);
            alert("Error analyzing image. Ensure the FastAPI backend is running.");
        } finally {
            // Reset UI
            analyzeBtn.style.display = 'block';
            loadingSpinner.style.display = 'none';
        }
    });

    function renderResults(data) {
        document.getElementById('empty-state').style.display = 'none';
        document.getElementById('result-state').style.display = 'block';
        
        // Show the image preview in results
        const reader = new FileReader();
        reader.onload = function(e) {
            document.getElementById('res-image').src = e.target.result;
        }
        reader.readAsDataURL(selectedFile);

        // Fill data
        document.getElementById('res-class').textContent = data.textile;
        document.getElementById('res-conf').textContent = `Confidence: ${(data.confidence || 0).toFixed(2)}%`;
        
        // Motifs list
        const motifContainer = document.getElementById('res-motif');
        motifContainer.innerHTML = '';
        if(data.motif) {
            data.motif.split(",").forEach(m => {
                let li = document.createElement('li');
                li.textContent = m.trim();
                motifContainer.appendChild(li);
            });
        }
        
        document.getElementById('res-region').textContent = data.region || "Unknown";
        document.getElementById('res-history').textContent = data.history || "No history generated.";
    }
});
