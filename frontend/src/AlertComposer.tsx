"use client";
import type { ReactNode } from "react";
import { LoaderCircle } from "lucide-react";
import { money, pct, type Asset, type Rule } from "./data";

type Props = {
  asset?: Asset;
  assetIcon: ReactNode;
  mode: "demo" | "live";
  authenticated: boolean;
  busy: boolean;
  direction: Rule["direction"];
  threshold: string;
  cooldown: number;
  band: string;
  error: string;
  observed: string;
  quality: string;
  t: (english: string, arabic: string) => string;
  onDirection: (value: Rule["direction"]) => void;
  onThreshold: (value: string) => void;
  onCooldown: (value: number) => void;
  onBand: (value: string) => void;
  onSave: () => void;
  onInspect: () => void;
};

export default function AlertComposer(p: Props) {
  const { t, asset } = p;
  return (
    <aside className="builder" aria-label="Alert builder">
      <div className="composer-heading">
        <h2>{t("New alert", "تنبيه جديد")}</h2>
        <span>{t("In-app", "داخل التطبيق")}</span>
      </div>
      <div className="composer-asset">
        {p.assetIcon}
        <div>
          <strong>{asset?.symbol || "—"}</strong>
          <span>{asset?.name || t("Select an asset", "اختر أصلًا")}</span>
        </div>
        <button type="button" onClick={p.onInspect} disabled={!asset}>
          {t("Details", "التفاصيل")}
        </button>
      </div>
      <form
        aria-label={t("Alert settings", "إعدادات التنبيه")}
        aria-describedby={p.error ? "composer-error" : undefined}
        className="composer-form"
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          p.onSave();
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && e.target instanceof HTMLInputElement) {
            e.preventDefault();
            p.onSave();
          }
        }}
      >
        <div className="composer-field">
          <label htmlFor="composer-direction">
            {t("Notify me about", "أريد التنبيه عن")}
          </label>
          <select
            id="composer-direction"
            aria-label="Alert direction"
            value={p.direction}
            onChange={(e) => p.onDirection(e.target.value as Rule["direction"])}
          >
            <option value="absolute">
              {t("Either premium or discount", "العلاوة أو الخصم")}
            </option>
            <option value="premium">{t("Premium only", "العلاوة فقط")}</option>
            <option value="discount">{t("Discount only", "الخصم فقط")}</option>
          </select>
        </div>
        <div className="composer-field">
          <label htmlFor="composer-threshold">
            {t("Price gap threshold", "عتبة فرق السعر")}
          </label>
          <div className="composer-number">
            <input
              id="composer-threshold"
              type="number"
              inputMode="decimal"
              min="0.100001"
              max="100"
              step="0.01"
              value={p.threshold}
              onChange={(e) => p.onThreshold(e.target.value)}
              aria-label="Builder threshold"
              aria-describedby="composer-current-gap"
            />
            <span aria-hidden="true">%</span>
          </div>
          <p id="composer-current-gap" className="composer-hint">
            {asset?.latest?.eligible
              ? t("Current gap: ", "الفرق الحالي: ") +
                pct(asset.latest.premium_pct)
              : t(
                  "Comparison unavailable until data checks pass.",
                  "المقارنة غير متاحة حتى اجتياز فحوص البيانات.",
                )}
          </p>
        </div>
        <div className="composer-field">
          <label htmlFor="composer-cooldown">
            {t("Minimum time between alerts", "أقل مدة بين التنبيهات")}
          </label>
          <select
            id="composer-cooldown"
            aria-label="Alert cooldown"
            value={p.cooldown}
            onChange={(e) => p.onCooldown(Number(e.target.value))}
          >
            {[60, 300, 900, 3600, 14400, 86400].map((s) => (
              <option key={s} value={s}>
                {s === 60
                  ? t("1 minute", "دقيقة واحدة")
                  : s < 3600
                    ? t(
                        `${s / 60} minutes`,
                        s === 900 ? "15 دقيقة" : `${s / 60} دقائق`,
                      )
                    : s === 86400
                      ? t("1 day", "يوم واحد")
                      : t(
                          `${s / 3600} hour${s > 3600 ? "s" : ""}`,
                          s === 3600 ? "ساعة واحدة" : `${s / 3600} ساعات`,
                        )}
              </option>
            ))}
          </select>
        </div>
        <details className="composer-advanced">
          <summary>{t("Advanced settings", "إعدادات متقدمة")}</summary>
          <div className="composer-field">
            <label htmlFor="composer-band">
              {t("Rearm margin", "هامش إعادة التفعيل")}
            </label>
            <div className="composer-number">
              <input
                id="composer-band"
                type="number"
                inputMode="decimal"
                min="0"
                max="100"
                step="0.01"
                value={p.band}
                onChange={(e) => p.onBand(e.target.value)}
                aria-label="Rearm margin"
                aria-describedby="composer-band-help"
              />
              <span aria-hidden="true">%</span>
            </div>
            <p id="composer-band-help" className="composer-hint">
              {t(
                "The gap must fall back by this amount before another alert can fire.",
                "يجب أن يتراجع الفرق بهذا المقدار قبل السماح بتنبيه آخر.",
              )}
            </p>
          </div>
        </details>
        {p.error && (
          <p id="composer-error" className="composer-error" role="alert">
            {p.error}
          </p>
        )}
        <button
          type="button"
          className="place-btn"
          aria-label={asset ? `Save alert for ${asset.symbol}` : "Save alert"}
          disabled={p.busy || !asset}
          onClick={p.onSave}
        >
          {p.busy && <LoaderCircle size={14} className="spin" />}
          {p.mode === "live" && !p.authenticated
            ? t("Connect wallet to save", "ربط المحفظة للحفظ")
            : t("Save alert", "حفظ التنبيه")}
        </button>
        <p className="composer-note">
          {p.mode === "demo"
            ? t(
                "Demo alerts stay in this browser. No external notifications.",
                "تنبيهات التجربة محفوظة في هذا المتصفح، ولا تُرسل إشعارات خارجية.",
              )
            : t(
                "Only eligible comparisons can trigger an in-app alert.",
                "تُطلق المقارنات المؤهلة فقط تنبيهًا داخل التطبيق.",
              )}
        </p>
      </form>
      <div className="composer-context">
        <dl className="builder-details">
          <div>
            <dt>{t("Token price", "سعر التوكن")}</dt>
            <dd>{money(asset?.latest?.token_price_usd)}</dd>
          </div>
          <div>
            <dt>{t("Reference price", "السعر المرجعي")}</dt>
            <dd>{money(asset?.latest?.reference_price_usd)}</dd>
          </div>
          <div>
            <dt>{t("Data quality", "جودة البيانات")}</dt>
            <dd>{p.quality}</dd>
          </div>
        </dl>
        <p>
          {t("Observed ", "المشاهدة ")}
          {p.observed}
          {p.mode === "demo" ? t(" · synthetic", " · اصطناعية") : ""}
        </p>
      </div>
    </aside>
  );
}
