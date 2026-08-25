function showError(message) {
  const errorMsg = document.getElementById('errorMsg');
  errorMsg.textContent = message;
}

async function handleLogin() {
  const email = document.getElementById('emailInput').value.trim();
  const password = document.getElementById('passwordInput').value;

  if (!email || !password) {
    showError("Email and password venum");
    return;
  }

  try {
    await auth.signInWithEmailAndPassword(email, password);
    window.location.href = "/";
  } catch (error) {
    showError(error.message);
  }
}

async function handleSignup() {
  const email = document.getElementById('emailInput').value.trim();
  const password = document.getElementById('passwordInput').value;

  if (!email || !password) {
    showError("Email and password venum");
    return;
  }

  try {
    await auth.createUserWithEmailAndPassword(email, password);
    window.location.href = "/";
  } catch (error) {
    showError(error.message);
  }
}

auth.onAuthStateChanged((user) => {
  if (user) {
    window.location.href = "/";
  }
});