
import { useState } from "react";
import { loginUser, registerUser } from "../services/authService";

function AuthPage({ onLogin }) {
  const [isRegister, setIsRegister] = useState(false);

  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [consent, setConsent] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      if (isRegister) {
        await registerUser({ consent,
          username,
          email,
          password,
        });

        setIsRegister(false);
        setPassword("");
      } else {
        const data = await loginUser(username, password);
        onLogin(data.access_token);
      }
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  const inputStyle =
    "w-full rounded-lg border border-slate-300 bg-white p-3 text-slate-800 placeholder:text-slate-400 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 dark:border-slate-600 dark:bg-slate-800 dark:text-white dark:placeholder:text-slate-500 dark:focus:ring-blue-900";

  const labelStyle =
    "mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300";

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 p-6 transition-colors dark:bg-slate-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-lg transition-colors dark:border-slate-700 dark:bg-slate-900">

        {/* Logo and heading */}
        <div className="mb-7 text-center">
          <h1 className="text-3xl font-bold text-blue-700 dark:text-blue-400">
            MediLens AI
          </h1>

          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Medical Report Understanding Assistant
          </p>
        </div>

        <h2 className="mb-6 text-2xl font-semibold text-slate-800 dark:text-white">
          {isRegister ? "Create Account" : "Welcome Back"}
        </h2>

        <form onSubmit={handleSubmit} className="space-y-4">

          {/* Username */}
          <div>
            <label className={labelStyle}>
              Username
            </label>

            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              minLength={3}
              maxLength={50}
              autoComplete="username"
              className={inputStyle}
              placeholder="Enter username"
            />
          </div>

          {/* Email */}
          {isRegister && (
            <div>
              <label className={labelStyle}>
                Email
              </label>

              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                className={inputStyle}
                placeholder="Enter email"
              />
            </div>
          )}

          {/* Password */}
          <div>
            <label className={labelStyle}>
              Password
            </label>

            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              maxLength={128}
              autoComplete={isRegister ? "new-password" : "current-password"}
              className={inputStyle}
              placeholder="Enter password"
            />
          </div>

          {/* Error */}
          {error && (
            <div className="rounded-lg bg-red-50 p-3 text-sm text-red-600 dark:bg-red-950 dark:text-red-300">
              {error}
            </div>
          )}

          {/* Submit */}
          {isRegister && (
            <label className="flex gap-2 text-sm">
              <input type="checkbox" required checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              I agree that extracted report values are stored, and that my questions and confirmed values are sent to Google Gemini.
            </label>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : isRegister
                ? "Create Account"
                : "Login"}
          </button>

        </form>

        {/* Switch Login / Register */}
        <div className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
          {isRegister
            ? "Already have an account?"
            : "Don't have an account?"}

          <button
            type="button"
            onClick={() => {
              setIsRegister(!isRegister);
              setError("");
              setPassword("");
            }}
            className="ml-2 font-semibold text-blue-600 hover:underline dark:text-blue-400"
          >
            {isRegister ? "Login" : "Register"}
          </button>
        </div>

      </div>
    </div>
  );
}

export default AuthPage;
