import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";
import { isDemoMode } from "../lib/demoMode";

const schema = z.object({
  email: z.string().email("Please enter a valid email address."),
  password: z.string().min(1, "Please enter your password."),
});

type FormValues = z.infer<typeof schema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      const user = await login(values.email, values.password);
      navigate(user.role === "ADMIN" ? "/admin" : "/dashboard");
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : "Could not sign in. Please try again."
      );
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-6 block text-center text-3xl font-bold text-teal-800">
          LABLYTICS
        </Link>
        <div className="mb-5">
          <DisclaimerBanner compact />
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="text-2xl font-bold text-slate-900">Sign in to your account</h1>
          <p className="mt-1 text-sm text-slate-600">
            Access your private uploaded lab reports and trends.
          </p>

          {isDemoMode() && (
            <div className="mt-4 rounded-lg border border-sky-300 bg-sky-50 p-3 text-xs text-sky-950">
              <p className="font-semibold">Browser-Only Static Demo Mode</p>
              <p className="mt-1">
                No backend connected — all data is 100% synthetic and stored locally in your
                browser.
              </p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => onSubmit({ email: "demo@example.com", password: "DemoUser123!" })}
                  className="rounded-md bg-teal-700 px-3 py-1.5 font-semibold text-white hover:bg-teal-800"
                >
                  Try Demo User
                </button>
                <button
                  type="button"
                  onClick={() => onSubmit({ email: "admin@example.com", password: "DemoAdmin123!" })}
                  className="rounded-md bg-indigo-700 px-3 py-1.5 font-semibold text-white hover:bg-indigo-800"
                >
                  Try Demo Admin
                </button>
              </div>
            </div>
          )}

          {serverError && (
            <div
              role="alert"
              className="mt-4 rounded-lg border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-900"
            >
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4" noValidate>
            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-slate-800">
                Email address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                {...register("email")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-base text-slate-900"
              />
              {errors.email && (
                <p className="mt-1 text-sm text-rose-700">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-semibold text-slate-800">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                {...register("password")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-base text-slate-900"
              />
              {errors.password && (
                <p className="mt-1 text-sm text-rose-700">{errors.password.message}</p>
              )}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-lg bg-teal-700 px-4 py-2.5 text-base font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
            >
              {isSubmitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-700">
            New to LABLYTICS?{" "}
            <Link to="/register" className="font-semibold text-teal-800 underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
