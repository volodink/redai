import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en.json";
import ru from "./locales/ru.json";
import lv from "./locales/lv.json";

function initialLanguage(): string {
  try {
    const value = localStorage.getItem("redai.locale");
    return value === "ru" || value === "lv" ? value : "en";
  } catch {
    return "en";
  }
}

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ru: { translation: ru }, lv: { translation: lv } },
  lng: initialLanguage(),
  fallbackLng: "en",
  supportedLngs: ["en", "ru", "lv"],
  initImmediate: false,
  interpolation: { escapeValue: false },
});
export default i18n;
