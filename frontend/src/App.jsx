
import ProfileSettings from "./components/ProfileSettings";
import Reports from "./components/Reports";
import ChatAssistant from "./components/ChatAssistant";
import AuthPage from "./components/AuthPage";

import { api } from "./services/ragService";
import { getCurrentUser } from "./services/authService";

import { useEffect, useState } from "react";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");

  const [session] = useState(() => JSON.parse(sessionStorage.getItem("medilens-session") || "null"));
  const [token, setToken] = useState(session?.token ?? null);
  const [currentUser, setCurrentUser] = useState(session?.user ?? null);
  const [stats, setStats] = useState([0, 0, 0]);
  const [knowledge, setKnowledge] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  const [selected, setSelected] = useState(null);

  useEffect(() => {
    if (token && currentUser) sessionStorage.setItem("medilens-session", JSON.stringify({ token, user: currentUser }));
  }, [token, currentUser]);

  // Load saved theme preference
  const [darkMode, setDarkMode] = useState(
    () => localStorage.getItem("medilens-theme") === "dark"
  );

  // Apply theme whenever it changes
  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);

    document.documentElement.style.colorScheme =
      darkMode ? "dark" : "light";

    localStorage.setItem(
      "medilens-theme",
      darkMode ? "dark" : "light"
    );
  }, [darkMode]);

  // Toggle theme
  const toggleTheme = () => {
    setDarkMode((previous) => !previous);
  };

  // Check backend connection
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend unavailable");
        }
        return response.json();
      })
      .then((data) => {
        setBackendStatus(data.status);
        setKnowledge(data.knowledge_updated ? `${data.sources} MedlinePlus pages, updated ${data.knowledge_updated}` : "Medical knowledge not downloaded yet");
      })
      .catch((error) => {
        console.error("Backend connection error:", error);
        setBackendStatus("Disconnected");
      });
  }, []);

  // Handle login
  const handleLogin = async (accessToken) => {
    setAuthLoading(true);

    try {
      const user = await getCurrentUser(accessToken);

      setToken(accessToken);
      setCurrentUser(user);
    } catch (error) {
      console.error("Authentication verification failed:", error);
      alert("Login verification failed. Please try again.");
      setToken(null);
      setCurrentUser(null);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    sessionStorage.removeItem("medilens-session");
    localStorage.removeItem("medilens_chat_history");
    setToken(null);
    setCurrentUser(null);
    setSelected(null);
  };

  const handleProfileUpdated = (updatedUser) => setCurrentUser(updatedUser);

  const deleteAccount = async () => {
    if (!window.confirm("Permanently delete your account and all reports?")) return;
    try {
      await api("/users/me", token, { method: "DELETE" });
      handleLogout();
    } catch (error) {
      alert(error.message);
    }
  };

  // Authentication page
  if (!token || !currentUser) {
    return (
      <AuthPage
        onLogin={handleLogin}
        loading={authLoading}
      />
    );
  }

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-800 dark:text-slate-100 transition-colors duration-300">

      {/* Sidebar */}
      <aside className="w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-700 p-6 hidden md:block">

        <h1 className="text-2xl font-bold text-blue-700 dark:text-blue-400">
          MediLens AI
        </h1>

        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          Your Health Information Assistant
        </p>

        <nav className="mt-10 space-y-3">

          {[
            ["#dashboard", "Dashboard"],
            ["#reports", "My Reports"],
            ["#compare", "Health Insights"],
            ["#assistant", "AI Assistant"],
            ["#settings", "Settings"],
          ].map(([href, label]) => (
            <a
              key={href}
              href={href}
              className="block p-3 text-slate-600 dark:text-slate-300 hover:bg-blue-50 dark:hover:bg-slate-800 hover:text-blue-700 dark:hover:text-blue-400 rounded-lg transition"
            >
              {label}
            </a>
          ))}

        </nav>
      </aside>

      {/* Main Content */}
      <main
        id="dashboard"
        className="flex-1 min-w-0 p-6 md:p-10"
      >

        {/* Header */}
        <header className="flex flex-wrap justify-between items-center gap-4 mb-10">

          <div>
            <h2 className="text-3xl font-bold text-slate-800 dark:text-white">
              Dashboard
            </h2>

            <p className="text-slate-500 dark:text-slate-400 mt-2">
              Welcome, {currentUser.username}!
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">

            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-700 transition"
            >
              {darkMode ? "☀️ Light Mode" : "🌙 Dark Mode"}
            </button>

            {/* Backend Status */}
            <div className="bg-white dark:bg-slate-800 px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-sm">
              Backend:

              <span
                className={`ml-2 font-semibold ${
                  backendStatus === "healthy"
                    ? "text-green-600"
                    : "text-red-600"
                }`}
              >
                {backendStatus}
              </span>
            </div>

            {/* Logout */}
            <button
              onClick={handleLogout}
              className="bg-red-50 dark:bg-red-950 text-red-600 dark:text-red-400 px-4 py-2 rounded-lg font-medium hover:bg-red-100 dark:hover:bg-red-900"
            >
              Logout
            </button>

          </div>
        </header>

        {/* Welcome Section */}
        <section className="bg-blue-700 rounded-2xl p-8 mb-8 text-white">

          <h3 className="text-2xl font-bold">
            Welcome to MediLens AI
          </h3>

          <p className="mt-3 text-blue-100">
            Upload your medical reports, understand test results
            and explore reliable health information.
          </p>

          <a
            href="#assistant"
            className="inline-block mt-6 bg-white text-blue-700 px-6 py-3 rounded-lg font-semibold"
          >
            Explore AI Assistant
          </a>

        </section>

        {/* Account Information */}
        <section className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-700 p-5 mb-8">

          <h3 className="font-semibold text-slate-800 dark:text-white">
            Account Information
          </h3>

          <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">
            Username: {currentUser.username}
          </p>

          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Email: {currentUser.email}
          </p>

        </section>

        {/* Statistics */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-8">

          {[
            ["Total Reports", stats[0]],
            ["Reports Analysed", stats[1]],
            ["Pending Reviews", stats[2]],
          ].map(([title, value]) => (

            <div
              key={title}
              className="bg-white dark:bg-slate-900 p-6 rounded-xl border border-slate-200 dark:border-slate-700"
            >

              <p className="text-slate-500 dark:text-slate-400 text-sm">
                {title}
              </p>

              <h3 className="text-3xl font-bold mt-3 text-slate-800 dark:text-white">
                {value}
              </h3>

            </div>

          ))}

        </section>

        <p className="mb-4 text-sm">{knowledge}</p>
        <section id="reports" className="mb-10 scroll-mt-8">
          <Reports token={token} selected={selected} onSelect={setSelected} onStats={setStats} />
        </section>

        {/* AI Assistant */}
        <section id="assistant" className="mb-10 scroll-mt-8">

          <ChatAssistant token={token} reportId={selected} />

        </section>

        {/* Profile Settings */}
        <section id="settings" className="mb-10 scroll-mt-8">

          <ProfileSettings
            currentUser={currentUser}
            token={token}
            onProfileUpdated={handleProfileUpdated}
          />

        </section>

        <button onClick={deleteAccount} className="text-red-600 underline">Delete my account and data</button>

        {/* Footer */}
        <footer className="text-center text-slate-400 text-sm mt-10">

          MediLens AI | Health information support, not medical diagnosis.

        </footer>

      </main>
    </div>
  );
}

export default App;
