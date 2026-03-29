'use client';

import Header from '@/components/Header';
import Hero from '@/components/Hero';
import WorkflowVisual from '@/components/WorkflowVisual';
import Features from '@/components/Features';
import Dashboard from '@/components/Dashboard';
import Benefits from '@/components/Benefits';
import Footer from '@/components/Footer';

export default function Home() {
  return (
    <main className="bg-dark">
      <Header />
      <Hero />
      <WorkflowVisual />
      <Features />
      <Dashboard />
      <Benefits />
      <Footer />
    </main>
  );
}
