
import { useEffect, useState } from "react";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((response) => response.json())
      .then((data) => {
        setBackendStatus(data.status);
      })
      .catch(() => {
        setBackendStatus("Disconnected");
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex">

      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 p-6 hidden md:block">

        <h1 className="text-2xl font-bold text-blue-700">
          MediLens AI
        </h1>

        <p className="text-xs text-slate-500 mt-1">
          Your Health Information Assistant
        </p>

        <nav className="mt-10 space-y-3">

          <div className="bg-blue-50 text-blue-700 p-3 rounded-lg font-medium">
            Dashboard
          </div>

          <div className="p-3 text-slate-600">
            My Reports
          </div>

          <div className="p-3 text-slate-600">
            Health Insights
          </div>

          <div className="p-3 text-slate-600">
            AI Assistant
          </div>

          <div className="p-3 text-slate-600">
            Settings
          </div>

        </nav>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-6 md:p-10">

        <header className="flex justify-between items-center mb-10">

          <div>
            <h2 className="text-3xl font-bold text-slate-800">
              Dashboard
            </h2>

            <p className="text-slate-500 mt-2">
              Understand your medical reports better.
            </p>
          </div>

          <div className="bg-white px-4 py-2 rounded-lg border text-sm">
            Backend:
            <span className={`ml-2 font-semibold ${
              backendStatus === "healthy"
                ? "text-green-600"
                : "text-red-600"
            }`}>
              {backendStatus}
            </span>
          </div>

        </header>

        {/* Welcome Section */}
        <section className="bg-blue-700 text-white rounded-2xl p-8 mb-8">

          <h3 className="text-2xl font-bold">
            Welcome to MediLens AI
          </h3>

          <p className="mt-3 text-blue-100">
            Upload your medical reports, understand test results
            and explore reliable health information.
          </p>

          <button className="mt-6 bg-white text-blue-700 px-6 py-3 rounded-lg font-semibold">
            Explore Dashboard
          </button>

        </section>

        {/* Statistics */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-8">

          {[
            ["Total Reports", "0"],
            ["Reports Analysed", "0"],
            ["Pending Reviews", "0"],
          ].map(([title, value]) => (

            <div key={title} className="bg-white p-6 rounded-xl border border-slate-200">

              <p className="text-slate-500 text-sm">
                {title}
              </p>

              <h3 className="text-3xl font-bold mt-3 text-slate-800">
                {value}
              </h3>

            </div>

          ))}

        </section>

        {/* Upload Section */}
        <section className="bg-white p-8 rounded-xl border border-slate-200">

          <h3 className="text-xl font-bold text-slate-800">
            Upload Medical Report
          </h3>

          <p className="text-slate-500 mt-2">
            Upload your laboratory report to get started.
          </p>

          <div className="mt-6 border-2 border-dashed border-blue-300 rounded-xl p-10 text-center">

            <div className="text-4xl mb-4">
              📄
            </div>

            <p className="font-semibold text-slate-700">
              Drag and drop your medical report
            </p>

            <p className="text-sm text-slate-400 mt-2">
              PDF, JPG or PNG
            </p>

            <button className="mt-5 bg-blue-700 text-white px-6 py-3 rounded-lg">
              Select Report
            </button>

          </div>

        </section>

        <footer className="text-center text-slate-400 text-sm mt-10">
          MediLens AI | Health information support, not medical diagnosis.
        </footer>

      </main>

    </div>
  );
}

export default App;
