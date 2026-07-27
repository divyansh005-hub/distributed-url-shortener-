
import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <div className="font-body-md text-body-md bg-black text-on-surface min-h-screen overflow-x-hidden">
      {/* Navigation */}
      <nav className="bg-surface/80 dark:bg-surface/80 top-0 z-50 sticky border-b border-outline-variant/30 backdrop-blur-xl">
        <div className="flex justify-between items-center w-full px-6 max-w-7xl mx-auto h-16">
          <div className="font-headline-md text-headline-md font-bold text-on-surface flex items-center gap-2">
            <span className="text-primary font-bold">⚡ Shorten.io</span>
          </div>
          <div className="hidden md:flex gap-6 items-center">
            <a className="text-primary font-bold border-b-2 border-primary pb-1 font-label-md text-label-md" href="/docs">Docs</a>
            <a className="text-on-surface-variant font-medium hover:text-primary transition-all duration-200 font-label-md text-label-md" href="#features">Features</a>
            <a className="text-on-surface-variant font-medium hover:text-primary transition-all duration-200 font-label-md text-label-md" href="https://github.com" target="_blank" rel="noreferrer">GitHub</a>
          </div>
          <div className="flex gap-4 items-center">
            <Link to="/login" className="text-on-surface-variant font-medium hover:text-primary px-2 py-1 transition-all font-label-md text-label-md">Login</Link>
            <Link to="/register" className="bg-primary-container text-on-primary-container px-6 py-2 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all font-label-md text-label-md">Register</Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <header className="relative pt-24 pb-24 px-6 overflow-hidden">
        <div className="absolute inset-0" style={{ backgroundImage: 'radial-gradient(#262626 1px, transparent 1px)', backgroundSize: '40px 40px' }} />
        <div className="max-w-7xl mx-auto relative z-10 text-center flex flex-col items-center">
          <div className="inline-flex items-center gap-2 px-4 py-1 border border-primary/30 bg-primary/5 rounded-full mb-8 animate-pulse">
            <span className="w-2 h-2 rounded-full bg-primary"></span>
            <span className="font-label-md text-label-md text-primary uppercase tracking-widest">v2.0 Now Available at the Edge</span>
          </div>
          <h1 className="font-display-lg text-4xl md:text-7xl font-bold text-on-surface max-w-4xl mb-6">
            Shorten at the <span className="text-primary">Edge</span>
          </h1>
          <p className="font-body-lg text-lg text-on-surface-variant max-w-2xl mb-12">
            Global low-latency redirects powered by distributed runtime. Eliminate 200ms round trips with our edge-native URL shortening infrastructure.
          </p>
          <div className="flex flex-col sm:flex-row gap-4">
            <Link to="/register" className="px-8 py-3 bg-primary-container text-on-primary-container rounded-lg font-headline-md text-headline-md flex items-center justify-center gap-2 hover:opacity-90 transition-all">
              Get Started Free
              <span className="ml-2">→</span>
            </Link>
            <a href="/docs" className="px-8 py-3 border border-outline-variant bg-surface-container-lowest text-on-surface rounded-lg font-headline-md text-headline-md flex items-center justify-center gap-2 hover:bg-surface-container transition-all">
              View Docs
            </a>
          </div>

          {/* Dashboard Preview Mockup */}
          <div className="mt-24 w-full max-w-4xl mx-auto rounded-xl border border-outline-variant/30 bg-surface-container-low p-2 shadow-[0_0_15px_rgba(124,58,237,0.2)]">
            <div className="bg-surface rounded-lg overflow-hidden border border-outline-variant/20 shadow-2xl">
              <div className="h-10 bg-surface-container-high flex items-center px-4 gap-2 border-b border-outline-variant/20">
                <div className="w-3 h-3 rounded-full bg-error/40"></div>
                <div className="w-3 h-3 rounded-full bg-tertiary/40"></div>
                <div className="w-3 h-3 rounded-full bg-primary/40"></div>
                <div className="flex-1"></div>
                <div className="bg-black/20 px-4 py-1 rounded text-[10px] font-label-md text-on-surface-variant">https://api.shorten.io/v1/create</div>
              </div>
              <div className="p-8 grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-4">
                  <div className="h-8 w-1/3 bg-surface-container-highest rounded"></div>
                  <div className="h-32 w-full bg-surface-container rounded border border-dashed border-outline-variant"></div>
                  <div className="flex gap-2">
                    <div className="h-10 flex-1 bg-primary/10 rounded border border-primary/20"></div>
                    <div className="h-10 flex-1 bg-surface-container-high rounded"></div>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="h-4 w-1/4 bg-on-surface-variant/20 rounded"></div>
                  <div className="p-2 bg-surface-container-high/50 rounded-lg space-y-1">
                    <div className="flex justify-between items-center"><div className="h-3 w-20 bg-primary/40 rounded"></div><div className="h-3 w-10 bg-on-surface-variant/20 rounded"></div></div>
                    <div className="flex justify-between items-center"><div className="h-3 w-24 bg-tertiary/40 rounded"></div><div className="h-3 w-10 bg-on-surface-variant/20 rounded"></div></div>
                    <div className="flex justify-between items-center"><div className="h-3 w-16 bg-primary/40 rounded"></div><div className="h-3 w-10 bg-on-surface-variant/20 rounded"></div></div>
                  </div>
                  <div className="h-32 w-full bg-surface-container rounded-lg border border-outline-variant/20"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Social Proof */}
      <section className="py-12 bg-black border-y border-outline-variant/10">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-12">
          <div className="flex items-center gap-4">
            <span className="text-on-surface-variant font-label-md text-label-md uppercase tracking-widest">Trusted by 10k+ devs at</span>
          </div>
          <div className="flex flex-wrap justify-center gap-12 opacity-50 grayscale contrast-125">
            <div className="flex items-center gap-2 text-headline-md font-bold">VERSEL</div>
            <div className="flex items-center gap-2 text-headline-md font-bold">CLOUDFLARE</div>
            <div className="flex items-center gap-2 text-headline-md font-bold">SUPABASE</div>
            <div className="flex items-center gap-2 text-headline-md font-bold">NETLIFY</div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="py-24 px-6 relative">
        <div className="max-w-7xl mx-auto">
          <div className="mb-24 text-center">
            <h2 className="font-headline-lg text-3xl font-bold mb-4">Built for Global Scale</h2>
            <p className="font-body-md text-on-surface-variant max-w-xl mx-auto">Engineered to handle millions of redirects with sub-millisecond overhead, distributed across 300+ edge locations.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="bg-surface/80 p-6 rounded-xl flex flex-col gap-4 border border-outline-variant/30">
              <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center border border-primary/20 text-primary font-bold text-xl">1</div>
              <h3 className="font-headline-md text-xl font-semibold">Global Scale</h3>
              <p className="text-on-surface-variant font-body-md">Your redirects are automatically replicated to nodes in Every continent, ensuring 10ms response times anywhere.</p>
            </div>
            <div className="bg-surface/80 p-6 rounded-xl flex flex-col gap-4 border border-outline-variant/30">
              <div className="w-12 h-12 rounded-lg bg-tertiary/10 flex items-center justify-center border border-tertiary/20 text-tertiary font-bold text-xl">2</div>
              <h3 className="font-headline-md text-xl font-semibold">Edge Runtime</h3>
              <p className="text-on-surface-variant font-body-md">Custom logic executed at the edge. Rewrite URLs, block malicious traffic, and rotate links using standard Web APIs.</p>
            </div>
            <div className="bg-surface/80 p-6 rounded-xl flex flex-col gap-4 border border-outline-variant/30">
              <div className="w-12 h-12 rounded-lg bg-secondary/10 flex items-center justify-center border border-secondary/20 text-secondary font-bold text-xl">3</div>
              <h3 className="font-headline-md text-xl font-semibold">Real-time Analytics</h3>
              <p className="text-on-surface-variant font-body-md">Privacy-first click tracking with sub-second propagation. See traffic spikes as they happen across your entire fleet.</p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 px-6">
        <div className="max-w-7xl mx-auto bg-surface/80 rounded-2xl p-12 flex flex-col md:flex-row items-center gap-12 border border-primary/20 overflow-hidden relative">
          <div className="absolute -right-24 -top-24 w-64 h-64 bg-primary/20 rounded-full blur-[80px]"></div>
          <div className="flex-1 relative z-10">
            <h2 className="font-display-lg text-3xl font-bold mb-4">Ready to shorten at the speed of light?</h2>
            <p className="font-body-lg text-on-surface-variant">Get started with our free tier. 100% API coverage. Global availability.</p>
          </div>
          <div className="relative z-10 flex flex-col sm:flex-row gap-4 w-full md:w-auto">
            <Link to="/register" className="bg-primary text-on-primary px-8 py-3 rounded-lg font-bold hover:scale-105 transition-transform text-center">Create Account</Link>
            <Link to="/login" className="border border-outline text-on-surface px-8 py-3 rounded-lg font-bold hover:bg-surface-container transition-all text-center">Login</Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-surface border-t border-outline-variant/20 mt-24">
        <div className="flex flex-col md:flex-row justify-between items-center py-12 px-6 max-w-7xl mx-auto gap-4">
          <div className="flex flex-col gap-2">
            <div className="font-headline-md font-bold text-on-surface">Shorten.io</div>
            <p className="font-body-md text-on-surface-variant max-w-xs">© 2024 Shorten.io. Built for the distributed edge. Powered by global compute.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
