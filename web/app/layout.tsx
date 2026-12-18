import "@fontsource-variable/dm-sans";
import "./styles.css";
export const metadata = {
  title: "Touchline • Football research",
  description:
    "Explore fixture coverage, historical forecasts, model performance and public evidence.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
