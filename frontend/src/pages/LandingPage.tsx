import React from "react";
import { Link } from "react-router-dom";
import { FileCheck2, Lock, TrendingUp, UploadCloud } from "lucide-react";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

export const LandingPage: React.FC = () => (
  <div className="min-h-screen bg-slate-50">
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
        <div className="flex items-center gap-2 text-2xl font-bold text-teal-800">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal-700 text-white">
            L
          </span>
          LABLYTICS
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/login"
            className="rounded-lg px-4 py-2 text-base font-medium text-slate-800 hover:bg-slate-100"
          >
            Sign In
          </Link>
          <Link
            to="/register"
            className="rounded-lg bg-teal-700 px-4 py-2 text-base font-semibold text-white hover:bg-teal-800"
          >
            Create Account
          </Link>
        </div>
      </div>
    </header>

    <main className="mx-auto max-w-6xl px-4 py-12">
      <div className="mb-8">
        <DisclaimerBanner />
      </div>

      <section className="grid gap-10 md:grid-cols-2 md:items-center">
        <div>
          <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            Read and track your lab reports in one calm, private place.
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-slate-700">
            Upload your PDF or photo lab reports, double-check every extracted value
            side by side with the original document, and view simple trends using
            only the reference ranges printed on your own reports.
          </p>
          <div className="mt-7 flex flex-wrap gap-4">
            <Link
              to="/register"
              className="rounded-lg bg-teal-700 px-6 py-3 text-base font-semibold text-white shadow hover:bg-teal-800"
            >
              Get Started Free
            </Link>
            <Link
              to="/login"
              className="rounded-lg border border-slate-300 bg-white px-6 py-3 text-base font-semibold text-slate-800 hover:bg-slate-100"
            >
              Sign In
            </Link>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          {[
            {
              icon: UploadCloud,
              title: "Safe Report Upload",
              text: "Accepts only PDF, PNG, and JPG/JPEG lab reports with format verification and encryption at rest.",
            },
            {
              icon: FileCheck2,
              title: "You Verify Every Row",
              text: "Nothing is saved as final until you review the original report side by side and click Confirm.",
            },
            {
              icon: TrendingUp,
              title: "Clear History & Trends",
              text: "Compare two or more reports using each report's printed reference range. Missing values stay blank.",
            },
            {
              icon: Lock,
              title: "Private by Design",
              text: "Your reports are encrypted and visible only to you. Delete any report permanently at any time.",
            },
          ].map(({ icon: Icon, title, text }) => (
            <div
              key={title}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <Icon className="h-7 w-7 text-teal-700" aria-hidden="true" />
              <h2 className="mt-3 text-lg font-bold text-slate-900">{title}</h2>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{text}</p>
            </div>
          ))}
        </div>
      </section>
    </main>
  </div>
);
