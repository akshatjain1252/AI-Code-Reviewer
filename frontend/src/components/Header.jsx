'use client';

import { motion } from 'framer-motion';
import { Code2, GitBranch } from 'lucide-react';

export default function Header() {
  return (
    <header className="fixed w-full top-0 z-50 glass-effect">
      <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
          className="flex items-center gap-3"
        >
          <div className="p-2 bg-gradient-to-r from-purple-500 to-purple-700 rounded-lg">
            <Code2 className="text-white" size={24} />
          </div>
          <div>
            <h1 className="text-xl font-bold gradient-text">AI Code Review</h1>
            <p className="text-xs text-purple-400">Automation System</p>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
          className="hidden md:flex items-center gap-8"
        >
          <a href="#workflow" className="hover:text-accent transition-colors">Workflow</a>
          <a href="#features" className="hover:text-accent transition-colors">Features</a>
          <a href="#dashboard" className="hover:text-accent transition-colors">Dashboard</a>
          <a href="#benefits" className="hover:text-accent transition-colors">Benefits</a>
          <button className="px-6 py-2 bg-gradient-to-r from-purple-500 to-purple-700 rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/20 transition-all">
            Get Started
          </button>
        </motion.div>
      </nav>
    </header>
  );
}
