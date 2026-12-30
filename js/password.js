export function checkPasswordStrength(password) {
    const meter = document.getElementById('password-strength-meter');
    const info = document.getElementById('password-info');
    
    // Reset
    meter.className = 'strength-meter';
    
    if (password.length === 0) {
        info.textContent = 'La contraseña debe tener al menos 6 caracteres';
        return;
    }
    
    if (password.length < 6) {
        meter.className = 'strength-meter strength-weak';
        info.textContent = 'Contraseña débil (muy corta)';
        return;
    }
    
    // Comprobar fortaleza
    let strength = 0;
    
    // Longitud
    if (password.length >= 8) strength++;
    if (password.length >= 12) strength++;
    
    // Caracteres diversos
    if (/[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[^A-Za-z0-9]/.test(password)) strength++;
    
    // Actualizar visualización
    if (strength <= 2) {
        meter.className = 'strength-meter strength-weak';
        info.textContent = 'Contraseña débil';
    } else if (strength <= 4) {
        meter.className = 'strength-meter strength-medium';
        info.textContent = 'Contraseña moderada';
    } else {
        meter.className = 'strength-meter strength-strong';
        info.textContent = 'Contraseña fuerte';
    }
}

// Función para verificar coincidencia de contraseñas
export function checkPasswordMatch() {
    const password = document.getElementById('register-password').value;
    const confirmPassword = document.getElementById('register-confirm-password').value;
    const matchInfo = document.getElementById('password-match-info');
    
    if (confirmPassword.length === 0) {
        matchInfo.textContent = '';
        return;
    }
    
    if (password === confirmPassword) {
        matchInfo.textContent = 'Las contraseñas coinciden';
        matchInfo.style.color = '#28a745';
    } else {
        matchInfo.textContent = 'Las contraseñas no coinciden';
        matchInfo.style.color = '#dc3545';
    }
}
