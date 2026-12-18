// FindIt NU frontend interactions.
document.addEventListener('DOMContentLoaded', () => {
  // Switch between the Login and Create Account forms.
  const tabs = document.querySelectorAll('[data-tab]');
  const authForms = ['login', 'register']
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  tabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      const selected = tab.dataset.tab;
      authForms.forEach((form) => {
        form.classList.toggle('hidden', form.id !== selected);
      });
      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle('active', active);
        item.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    });
  });

  // Password strength feedback.
  const password = document.getElementById('password');
  const strengthBar = document.getElementById('strength-bar');
  const strengthText = document.getElementById('strength-text');
  if (password && strengthBar && strengthText) {
    password.addEventListener('input', () => {
      const value = password.value;
      let score = 0;
      if (value.length >= 8) score++;
      if (/[A-Z]/.test(value)) score++;
      if (/[a-z]/.test(value)) score++;
      if (/[0-9]/.test(value)) score++;
      if (/[^A-Za-z0-9]/.test(value)) score++;
      strengthBar.style.width = `${score * 20}%`;
      strengthText.textContent = ['Enter a password.', 'Very weak', 'Weak', 'Fair', 'Good', 'Strong'][score];
    });
  }

  // Confirm password before submitting registration.
  const registerForm = document.getElementById('register');
  if (registerForm) {
    registerForm.addEventListener('submit', (event) => {
      const pass = registerForm.querySelector('input[name="password"]');
      const confirm = registerForm.querySelector('input[name="confirm_password"]');
      if (pass && confirm && pass.value !== confirm.value) {
        event.preventDefault();
        confirm.setCustomValidity('Passwords do not match.');
        confirm.reportValidity();
      } else if (confirm) {
        confirm.setCustomValidity('');
      }
    });
    const confirm = registerForm.querySelector('input[name="confirm_password"]');
    const pass = registerForm.querySelector('input[name="password"]');
    if (confirm && pass) {
      confirm.addEventListener('input', () => confirm.setCustomValidity(''));
    }
  }

  // Date fields use the browser's native date input. Its value is submitted
  // in ISO format (YYYY-MM-DD), so avoid a second JavaScript parser that can
  // reject valid dates because of browser locale or timezone differences.

});