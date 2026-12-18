export function Hero() {
  return (
    <section className="min-h-screen bg-gradient-to-r from-purple-600 to-blue-500 transition-all">
      <div className="absolute -top-20 left-10 h-72 w-72 rounded-full bg-fuchsia-500 blur-3xl" />
      <span className="text-xs uppercase tracking-widest text-purple-300">Introducing Nova 2.0</span>
      <h1 className="font-black bg-clip-text text-transparent bg-gradient-to-r from-violet-400 to-pink-400">
        Supercharge your workflow with <em>AI</em>
      </h1>
      <p className="mt-[13px]">Welcome back, Anna! Trusted by 10,000+ teams</p>
      <button className="shadow-purple-500/50 hover:scale-105 animate-pulse">Get started</button>
      <a href="#">Learn more →</a>
      <img src="https://i.pravatar.cc/80" alt="" />
    </section>
  );
}
