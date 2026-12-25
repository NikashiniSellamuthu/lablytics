import React, { createContext, useContext, useState } from "react";
import en from "./locales/en.json";
import ta from "./locales/ta.json";

export type SupportedLocale = "en" | "ta";
const LOCALES: Record<SupportedLocale, typeof en> = { en, ta };

interface I18nContextValue {
  locale: SupportedLocale;
  setLocale: (lang: SupportedLocale) => void;
  t: (path: string) => string;
}

const I18nContext = createContext<I18nContextValue>({
  locale: "en",
  setLocale: () => {},
  t: (path) => path,
});

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const initial = (localStorage.getItem("lablytics_locale") as SupportedLocale) || "en";
  const [locale, setLocaleState] = useState<SupportedLocale>(initial === "ta" ? "ta" : "en");

  const setLocale = (lang: SupportedLocale) => {
    setLocaleState(lang);
    localStorage.setItem("lablytics_locale", lang);
    document.documentElement.lang = lang;
  };

  const t = (path: string): string => {
    const parts = path.split(".");
    let cur: unknown = LOCALES[locale];
    for (const part of parts) {
      if (cur && typeof cur === "object" && part in cur) {
        cur = (cur as Record<string, unknown>)[part];
      } else {
        return path;
      }
    }
    return typeof cur === "string" ? cur : path;
  };

  return (
    <I18nContext.Provider value={{ locale, setLocale, t }}>
      {children}
    </I18nContext.Provider>
  );
};

export function useI18n() {
  return useContext(I18nContext);
}
