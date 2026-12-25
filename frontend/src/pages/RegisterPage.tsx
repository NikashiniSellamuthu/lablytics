import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";

const schema = z.object({
  full_name: z.string().min(2, "Please enter at least 2 characters."),
  email: z.string().email("Please enter a valid email address."),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters long.")
    .regex(/[A-Za-z]/, "Include at least one letter.")
    .regex(/[0-9]/, "Include at least one number."),
  acceptNotice: z.literal(true, {
    errorMap: () => ({ message: "Please acknowledge the privacy and non-diagnostic notice." }),
  }),
});

type FormValues = z.infer<typeof schema>;

export const RegisterPage: React.FC = () => {
  const { register: registerUser } = useAuth();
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
      await registerUser(values.email, values.password, values.full_name);
      navigate("/dashboard");
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : "Could not create account. Please try again."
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
          <h1 className="text-2xl font-bold text-slate-900">Create your account</h1>
          <p className="mt-1 text-sm text-slate-600">
            Your uploaded reports are encrypted and kept private to your account.
          </p>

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
              <label htmlFor="full_name" className="block text-sm font-semibold text-slate-800">
                Full name
              </label>
              <input
                id="full_name"
                type="text"
                {...register("full_name")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-base"
              />
              {errors.full_name && (
                <p className="mt-1 text-sm text-rose-700">{errors.full_name.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-slate-800">
                Email address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                {...register("email")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-base"
              />
              {errors.email && (
                <p className="mt-1 text-sm text-rose-700">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-semibold text-slate-800">
                Password (min 8 chars, letter + number)
              </label>
              <input
                id="password"
                type="password"
                autoComplete="new-password"
                {...register("password")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-base"
              />
              {errors.password && (
                <p className="mt-1 text-sm text-rose-700">{errors.password.message}</p>
              )}
            </div>

            <label className="flex items-start gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                {...register("acceptNotice")}
                className="mt-1 h-4 w-4 rounded border-slate-300"
              />
              <span>
                I understand that LABLYTICS only helps read and track values printed on
                my lab report and does not provide medical advice or diagnoses.
              </span>
            </label>
            {errors.acceptNotice && (
              <p className="text-sm text-rose-700">{errors.acceptNotice.message}</p>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-lg bg-teal-700 px-4 py-2.5 text-base font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
            >
              {isSubmitting ? "Creating account..." : "Create Account"}
            </button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-700">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-teal-800 underline">
              Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
