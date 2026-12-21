import "./globals.css";

export const metadata = { title: "Twiggy Genie | India AI Open" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en-IN"><body>{children}</body></html>;
}
