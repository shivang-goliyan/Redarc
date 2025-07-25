<script setup lang="ts">
definePageMeta({
  layout: false,
})
</script>

<template>
  <div class="min-h-screen bg-bg-dark font-mono text-slate-100 overflow-x-hidden">
    <!-- Navigation -->
    <header class="sticky top-0 z-50 flex items-center justify-between border-b border-zinc-800/50 bg-bg-dark/80 backdrop-blur-md px-6 py-4 md:px-12">
      <div class="flex items-center gap-3">
        <img src="/logo.svg" alt="REDARC" class="h-7 w-7" />
        <h2 class="text-xl font-bold tracking-tighter uppercase">REDARC</h2>
      </div>
      <nav class="hidden md:flex items-center gap-10">
        <a class="text-xs font-bold tracking-widest uppercase hover:text-primary transition-colors text-slate-400" href="#engine">Engine</a>
        <a class="text-xs font-bold tracking-widest uppercase hover:text-primary transition-colors text-slate-400" href="#terminal">Terminal</a>
        <a class="text-xs font-bold tracking-widest uppercase hover:text-primary transition-colors text-slate-400" href="#heatmap">Heatmap</a>
        <a class="text-xs font-bold tracking-widest uppercase hover:text-primary transition-colors text-slate-400" href="#cve">CVE Matcher</a>
      </nav>
      <NuxtLink
        to="/login"
        class="bg-primary text-black px-6 py-2 text-xs font-bold tracking-widest uppercase hover:bg-primary/90 transition-colors"
      >
        INITIALIZE_SCAN
      </NuxtLink>
    </header>

    <!-- Hero Section -->
    <section class="relative flex min-h-[70vh] flex-col items-center justify-center px-6 py-20 text-center overflow-hidden border-b border-zinc-800">
      <!-- Grid background -->
      <div class="absolute inset-0 z-0 opacity-10 pointer-events-none terminal-grid"></div>
      <div class="absolute inset-0 z-0 opacity-15 pointer-events-none flex items-center justify-center">
        <svg class="w-full h-full max-w-4xl" viewBox="0 0 100 100">
          <circle cx="50" cy="50" fill="none" r="30" stroke="#CCFF00" stroke-width="0.2" />
          <line stroke="#CCFF00" stroke-width="0.1" x1="10" x2="90" y1="10" y2="90" />
          <line stroke="#CCFF00" stroke-width="0.1" x1="90" x2="10" y1="10" y2="90" />
        </svg>
      </div>

      <div class="relative z-10 flex flex-col items-center max-w-5xl">
        <div class="mb-4 inline-block border border-primary px-3 py-1 bg-primary/10">
          <span class="text-[10px] font-bold tracking-widest text-primary uppercase">System Status: Active</span>
        </div>
        <h1 class="text-4xl md:text-7xl font-bold leading-none tracking-tighter uppercase mb-8">
          REDARC: THE <span class="text-primary italic">BAYESIAN</span><br/>RISK ENGINE.
        </h1>
        <p class="text-slate-400 max-w-2xl text-sm md:text-base tracking-tight mb-10 uppercase">
          Industrial technical risk assessment powered by non-linear Bayesian logic and real-time vulnerability indexing.
        </p>
        <NuxtLink
          to="/login"
          class="group relative flex items-center justify-center bg-primary p-1"
        >
          <div class="bg-bg-dark px-8 py-4 text-primary text-lg font-bold tracking-widest group-hover:bg-primary group-hover:text-black transition-all duration-300">
            [ INITIALIZE_SCAN ]
          </div>
        </NuxtLink>
      </div>
    </section>

    <!-- Features Section -->
    <section id="engine" class="px-6 md:px-12 py-16 border-b border-zinc-800">
      <div class="flex items-center gap-2 mb-2">
        <span class="text-primary text-[10px] font-bold tracking-widest uppercase">OPERATIONAL_DASH_V1.0</span>
      </div>
      <div class="h-px bg-zinc-800 mb-8"></div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Live terminal output -->
        <div id="terminal" class="bg-industrial border border-zinc-800">
          <div class="p-4 flex justify-between items-center border-b border-zinc-800">
            <span class="text-xs font-bold text-primary uppercase">LIVE_TERMINAL_OUTPUT</span>
            <span class="text-[10px] text-zinc-500">0.003ms latency</span>
          </div>
          <div class="p-4 text-[11px] text-zinc-500 space-y-1 font-mono">
            <p class="text-primary">> INITIALIZING_REDARC_CORE...</p>
            <p>> LOADING_BAYESIAN_DATA_MODELS [OK]</p>
            <p>> FETCHING_CVE_DATABASE_UPDATES... 4.2M ENTRIES FOUND</p>
            <p>> CONNECTION_ESTABLISHED_PORT_8829</p>
            <p class="text-zinc-600">> SCANNING_NET_SLICE_0x003...</p>
            <p class="text-zinc-600">> SCANNING_NET_SLICE_0x004...</p>
            <p class="text-zinc-600">> SCANNING_NET_SLICE_0x005...</p>
            <p class="text-primary font-bold">> ALERT: ANOMALY_DETECTED_NODE_77</p>
            <p class="text-primary">> RE-CALCULATING_PROBABILITY_MATRIX...</p>
            <p class="text-zinc-600">> UPDATING_HEATMAP_COORDINATES...</p>
          </div>
        </div>

        <!-- Risk heatmap preview -->
        <div id="heatmap" class="bg-industrial border border-zinc-800">
          <div class="p-4 flex justify-between items-center border-b border-zinc-800">
            <span class="text-xs font-bold uppercase">RISK HEATMAP</span>
            <span class="material-symbols-outlined text-zinc-500 text-sm">grid_view</span>
          </div>
          <div class="p-6 flex items-center justify-center h-48">
            <div class="grid grid-cols-5 gap-1">
              <div v-for="i in 15" :key="i" :class="[
                'w-10 h-10 border border-zinc-800',
                i === 11 ? 'bg-primary/30' : i === 7 || i === 13 ? 'bg-primary/15' : 'bg-zinc-800/50'
              ]" />
            </div>
          </div>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
        <!-- CVE Matcher -->
        <div id="cve" class="bg-industrial border border-zinc-800 p-6">
          <span class="material-symbols-outlined text-primary text-3xl mb-3">security</span>
          <h3 class="text-sm font-bold uppercase">CVE MATCHER</h3>
          <p class="text-[10px] text-zinc-500 mt-2">
            Sharp 1px stroke detection for precise vulnerability identification within packet streams.
          </p>
          <NuxtLink to="/login" class="text-primary text-xs font-bold mt-4 flex items-center gap-1 hover:underline">
            EXECUTE MATCHER >
          </NuxtLink>
        </div>

        <!-- Database stats -->
        <div class="bg-primary p-6">
          <p class="text-[10px] text-black/60 font-bold uppercase tracking-widest">DATABASE EFFICIENCY</p>
          <p class="text-5xl font-bold text-black mt-2">4.2M</p>
          <p class="text-sm font-bold text-black uppercase mt-1">VULNERABILITIES INDEXED</p>
          <div class="flex items-center gap-4 mt-4 text-[10px] text-black/60">
            <span>+15.4% SCALE</span>
            <span>GLOBAL_INDEX</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Bottom features -->
    <section class="px-6 md:px-12 py-12 grid grid-cols-2 md:grid-cols-4 gap-6 border-b border-zinc-800">
      <div>
        <p class="text-[10px] text-zinc-500 font-bold uppercase">ENGINE_CORE</p>
        <p class="text-sm font-bold uppercase mt-1">MULTI-THREADED BAYESIAN LOGIC</p>
      </div>
      <div>
        <p class="text-[10px] text-zinc-500 font-bold uppercase">DATA_LATENCY</p>
        <p class="text-sm font-bold uppercase mt-1">&lt; 0.003MS PROCESSING</p>
      </div>
      <div>
        <p class="text-[10px] text-zinc-500 font-bold uppercase">INTEGRATION</p>
        <p class="text-sm font-bold uppercase mt-1">UNIFIED CVE API STREAM</p>
      </div>
      <div>
        <p class="text-[10px] text-zinc-500 font-bold uppercase">COMPLIANCE</p>
        <p class="text-sm font-bold uppercase mt-1">SOX-742 INDUSTRIAL GRADE</p>
      </div>
    </section>

    <!-- Footer -->
    <footer class="px-6 md:px-12 py-12 border-t border-zinc-800">
      <div class="grid grid-cols-1 md:grid-cols-4 gap-8">
        <div>
          <div class="flex items-center gap-2 mb-4">
            <img src="/logo.svg" alt="REDARC" class="h-6 w-6" />
            <span class="font-bold">REDARC</span>
          </div>
          <p class="text-[10px] text-zinc-500 leading-relaxed">
            THE PREMIER BAYESIAN RISK ENGINE FOR MISSION CRITICAL INDUSTRIAL ASSETS. REDARC PROVIDES UNPARALLELED PRECISION IN HIGH-DENSITY THREAT ENVIRONMENTS.
          </p>
        </div>
        <div>
          <p class="text-xs font-bold text-primary mb-3">MODULES</p>
          <div class="space-y-2 text-xs text-zinc-400">
            <p>SCAN_CORE</p>
            <p>LOG_MATRIX</p>
            <p>API_BRIDGE</p>
          </div>
        </div>
        <div>
          <p class="text-xs font-bold text-primary mb-3">NETWORK</p>
          <div class="space-y-2 text-xs text-zinc-400">
            <p>TERMINAL</p>
            <p>NODES</p>
            <p>STATUS</p>
          </div>
        </div>
        <div class="text-right">
          <p class="text-[10px] text-zinc-500">&copy; 2024 REDARC SYSTEMS. NO_LICENSE_REQUIRED_FOR_SANDBOX.</p>
        </div>
      </div>
    </footer>
  </div>
</template>
