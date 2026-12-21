import Link from "next/link";

export default function Home() {
  return (
    <main className="grid min-h-dvh place-items-center bg-orange-50 px-6 text-center text-stone-900">
      <section>
        <p className="text-xs font-bold uppercase tracking-[.2em] text-orange-800">
          India AI Open · Round 2
        </p>
        <h1 className="mt-5 text-5xl font-black tracking-tight sm:text-7xl">
          Twiggy <span className="text-orange-700">Genie</span>
        </h1>
        <p className="mx-auto mt-6 max-w-md text-lg text-stone-700">
          Tell Genie what you’re craving, what to avoid and how much to spend.
        </p>
        <p className="mt-8 inline-block rounded-full border border-orange-200 bg-white px-4 py-2 text-sm">
          Ordering coming soon
        </p>
        <nav className="mt-6 flex justify-center gap-5 text-orange-800 underline">
          <Link href="/signup">Sign up</Link><Link href="/login">Log in</Link><Link href="/profile">Profile</Link>
        </nav>
      </section>
    </main>
  );
}
