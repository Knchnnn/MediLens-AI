
import { useEffect, useState } from "react";
import { updateUserProfile } from "../services/authService";

function ProfileSettings({ currentUser, token, onProfileUpdated }) {
  const [username, setUsername] = useState(currentUser?.username || "");
  const [email, setEmail] = useState(currentUser?.email || "");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setUsername(currentUser?.username || "");
    setEmail(currentUser?.email || "");
  }, [currentUser]);

  async function handleSubmit(e) {
    e.preventDefault();

    setLoading(true);
    setMessage("");
    setError("");

    try {
      const updatedUser = await updateUserProfile(
        { username, email },
        token
      );

      setMessage("Profile updated successfully!");

      if (onProfileUpdated) {
        onProfileUpdated(updatedUser);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const inputStyle =
    "w-full rounded-lg border border-slate-300 bg-white p-3 text-slate-800 placeholder:text-slate-400 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 dark:border-slate-600 dark:bg-slate-800 dark:text-white dark:focus:ring-blue-900";

  const labelStyle =
    "mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300";

  return (
    <section className="mt-8 rounded-xl border border-slate-200 bg-white p-6 shadow transition-colors dark:border-slate-700 dark:bg-slate-900">

      <h2 className="mb-5 text-xl font-bold text-slate-800 dark:text-white">
        Profile Settings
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
            minLength={3}
            maxLength={50}
            required
            className={inputStyle}
          />
        </div>

        {/* Email */}
        <div>
          <label className={labelStyle}>
            Email Address
          </label>

          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            className={inputStyle}
          />
        </div>

        {/* Save Button */}
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-blue-600 px-5 py-2.5 font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? "Saving..." : "Save Changes"}
        </button>

      </form>

      {/* Success Message */}
      {message && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700 dark:bg-green-950 dark:text-green-300">
          {message}
        </p>
      )}

      {/* Error Message */}
      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
          {error}
        </p>
      )}

    </section>
  );
}

export default ProfileSettings;
