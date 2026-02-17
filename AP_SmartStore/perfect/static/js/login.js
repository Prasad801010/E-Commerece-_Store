document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    const errorMessage = document.getElementById('error-message');

    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        console.log('Form submitted'); // Debug log
        
        const fullname = document.getElementById('fullname').value;
        const mobile = document.getElementById('mobile').value;

        // Basic validation
        if (!fullname.trim()) {
            errorMessage.textContent = 'Please enter your name';
            return;
        }

        if (mobile.length !== 10 || !/^\d+$/.test(mobile)) {
            errorMessage.textContent = 'Please enter a valid 10-digit mobile number';
            return;
        }

        try {
            console.log('Sending request'); // Debug log
            const response = await fetch('/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    fullname: fullname,
                    mobile: mobile
                })
            });

            const data = await response.json();
            console.log('Response:', data); // Debug log
            
            if (data.success) {
                console.log('Login successful, redirecting...'); // Debug log
                window.location.href = '/home';
            } else {
                errorMessage.textContent = data.message || 'Login failed. Please try again.';
            }
        } catch (error) {
            console.error('Error:', error);
            errorMessage.textContent = 'An error occurred. Please try again.';
        }
    });

    // Real-time mobile number validation
    const mobileInput = document.getElementById('mobile');
    mobileInput.addEventListener('input', function() {
        this.value = this.value.replace(/\D/g, '').slice(0, 10);
    });
}); 