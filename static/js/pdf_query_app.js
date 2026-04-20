function loadUserInfo() {
  // ✅ Load user name and email from localStorage
  const userPanel = document.querySelector('.user-panel');
  const storedName = localStorage.getItem('userName');
  const storedEmail = localStorage.getItem('userEmail');

  if (userPanel && storedName && storedEmail) {
      userPanel.innerHTML = `<p>👋 <strong>${storedName}</strong><br/><small>📧 ${storedEmail}</small></p>`;
    }
}
function setUserInfo(name, email) {
  localStorage.setItem('userName', name);
  localStorage.setItem('userEmail', email);
  loadUserInfo();
}
function toggleTheme() {
  const body = document.body;
  const currentTheme = body.getAttribute("data-theme");
  const newTheme = currentTheme === "dark" ? "light" : "dark";
  body.setAttribute("data-theme", newTheme);
  localStorage.setItem("theme", newTheme);
}

function updateProfile() {
  const newName = document.getElementById("name").value;
  const newEmail = document.getElementById("email").value;
  console.log("Updating profile with:", newName, newEmail);
  localStorage.setItem("userName", newName);
  localStorage.setItem("userEmail", newEmail);
  loadUserInfo(); // ✅ Update sidebar immediately
}

document.addEventListener("DOMContentLoaded", () => {
const savedTheme = localStorage.getItem("theme");
if (savedTheme) {
  document.body.setAttribute("data-theme", savedTheme);
}

loadUserInfo(); // ✅ Load user info on page load
});

//Alert toast to display notification
function showMessageBar(message) {
// Check if one already exists — remove it first
let existingBar = document.getElementById("msg-bar");
if (existingBar) {
  existingBar.remove();
}

// Create the error bar div
const messageBar = document.createElement("div");
messageBar.id = "msg-bar";
messageBar.textContent = message;

// Apply styles dynamically
Object.assign(messageBar.style, {
  position: "fixed",
  bottom: "-50px",
  left: "50%",
  transform: "translateX(-50%)",
  backgroundColor: "#d9534f",
  color: "white",
  padding: "12px 24px",
  borderRadius: "6px",
  boxShadow: "0 4px 8px rgba(0,0,0,0.3)",
  zIndex: "9999",
  fontSize: "16px",
  transition: "bottom 0.5s ease",
});

// Add it to the body
document.body.appendChild(messageBar);

// Trigger the slide-up animation
setTimeout(() => {
  messageBar.style.bottom = "20px";
}, 10);

// Hide and remove it after 5 seconds
setTimeout(() => {
  messageBar.style.bottom = "-50px";
  setTimeout(() => {
    messageBar.remove();
  }, 500);
}, 5000);
}