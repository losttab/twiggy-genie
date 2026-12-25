import "./globals.css";
import { themeBoot } from "../lib/theme";

export const metadata = {
  title: "Twiggy Genie | Good food. Less thinking.",
  description: "Your personal food ordering workspace.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en-IN" suppressHydrationWarning>
    <head><script dangerouslySetInnerHTML={{ __html: themeBoot }} /></head>
    <body>{children}</body>
  </html>;
}
