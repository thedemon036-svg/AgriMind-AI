const $ = (id) => document.getElementById(id);
let language = "en";

function showToast(message) {
  const toast = $("toast"); toast.textContent = message; toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}
function applyLanguage() {
  language = $("languageSelect").value;
  document.documentElement.lang = language;
  document.querySelectorAll("[data-en][data-kn]").forEach(el => {
    el.innerHTML = el.dataset[language];
  });
  $("chatInput").placeholder = language === "kn" ? "ಬೆಳೆ, ಮಣ್ಣು, ಕೀಟಗಳ ಬಗ್ಗೆ ಕೇಳಿ..." : "Ask about crops, soil, pests...";
}
$("languageSelect").addEventListener("change", applyLanguage);

function addMessage(text, who) {
  const row = document.createElement("div"); row.className = `message ${who}`;
  if (who === "bot") {
    const avatar = document.createElement("div"); avatar.className = "avatar"; avatar.textContent = "🌱"; row.appendChild(avatar);
  }
  const bubble = document.createElement("div"); bubble.className = "bubble";
  const name = document.createElement("b"); name.textContent = who === "bot" ? "AgriMind AI" : (language === "kn" ? "ನೀವು" : "You");
  const p = document.createElement("p"); p.textContent = text;
  bubble.append(name, p); row.appendChild(bubble); $("chatMessages").appendChild(row);
  $("chatMessages").scrollTop = $("chatMessages").scrollHeight;
}
$("chatForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = $("chatInput").value.trim(); if (!message) return;
  addMessage(message, "user"); $("chatInput").value = "";
  $("sendBtn").disabled = true; $("sendBtn").textContent = "...";
  try {
    const res = await fetch("/api/chat", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({message, language})});
    const data = await res.json(); if (!res.ok) throw new Error(data.error || "Request failed");
    addMessage(data.reply, "bot");
  } catch (err) { addMessage("Sorry, something went wrong. Please try again.", "bot"); showToast(err.message); }
  finally { $("sendBtn").disabled = false; $("sendBtn").textContent = "Send ↑"; }
});

function showResult(id, text) { const el = $(id); el.textContent = text; el.classList.add("show"); }
$("cropForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {};
  ["nitrogen","phosphorus","potassium","ph","rainfall"].forEach(k => payload[k] = $(k).value);
  showResult("cropResult", language === "kn" ? "ಸಲಹೆ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ..." : "Preparing crop suggestions...");
  try {
    const res = await fetch("/api/crop", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const data = await res.json(); if (!res.ok) throw new Error(data.error);
    showResult("cropResult", data.reply);
  } catch(err) { showResult("cropResult", err.message); }
});
$("diseaseForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = $("plantImage").files[0]; if (!file) return;
  const form = new FormData(); form.append("image", file); form.append("language", language);
  showResult("diseaseResult", language === "kn" ? "ಚಿತ್ರವನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ..." : "Reviewing image...");
  try {
    const res = await fetch("/api/disease", {method:"POST",body:form});
    const data = await res.json(); if (!res.ok) throw new Error(data.error);
    showResult("diseaseResult", data.reply);
  } catch(err) { showResult("diseaseResult", err.message); }
});
$("weatherForm").addEventListener("submit", async (e) => {
  e.preventDefault(); const city = $("cityInput").value.trim(); if (!city) return;
  $("weatherResult").textContent = "Loading weather...";
  try {
    const res = await fetch("/api/weather?city=" + encodeURIComponent(city));
    const data = await res.json(); if (!res.ok) throw new Error(data.error);
    $("weatherResult").innerHTML = "";
    const stats = [
      [data.temperature ?? "—", "Temperature °C"],
      [data.humidity ?? "—", "Humidity %"],
      [data.rain_chance ?? "—", "Rain chance %"],
      [data.rain_sum ?? "—", "Rain today mm"],
      [data.wind ?? "—", "Wind km/h"]
    ];
    stats.forEach(([value,label]) => {
      const card = document.createElement("div"); card.className = "weather-stat";
      const b = document.createElement("b"); b.textContent = value;
      const span = document.createElement("span"); span.textContent = label;
      card.append(b,span); $("weatherResult").appendChild(card);
    });
    showToast(`Weather: ${data.city}, ${data.country}`);
  } catch(err) { $("weatherResult").textContent = err.message; }
});
