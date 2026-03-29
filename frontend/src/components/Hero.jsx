'use client';

import { motion } from 'framer-motion';
import { ArrowRight, CheckCircle } from 'lucide-react';

export default function Hero() {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.2,
        delayChildren: 0.3,
      },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.8 },
    },
  };

  return (
    <section className="min-h-screen flex items-center justify-center relative overflow-hidden pt-20">
      {/* Animated background elements */}
      <motion.div
        className="absolute top-10 right-10 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl"
        animate={{ y: [0, -20, 0] }}
        transition={{ duration: 4, repeat: Infinity }}
      />
      <motion.div
        className="absolute bottom-10 left-10 w-96 h-96 bg-purple-700/10 rounded-full blur-3xl"
        animate={{ y: [0, 20, 0] }}
        transition={{ duration: 4, repeat: Infinity }}
      />

      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10"
      >
        <motion.div variants={itemVariants} className="mb-6">
          <span className="inline-block px-4 py-2 rounded-full bg-purple-500/10 border border-purple-400/30 text-purple-300 text-sm font-medium">
            ✨ Next-Gen Code Quality
          </span>
        </motion.div>

        <motion.h1
          variants={itemVariants}
          className="text-5xl md:text-7xl font-bold mb-6 gradient-text"
        >
          Automated AI-Powered Code Review
        </motion.h1>

        <motion.p
          variants={itemVariants}
          className="text-lg md:text-xl text-gray-300 mb-4 max-w-2xl mx-auto"
        >
          Intelligent security scanning, code quality analysis, and AI-powered insights powered by LangGraph and Claude
        </motion.p>

        <motion.ul
          variants={itemVariants}
          className="flex flex-col sm:flex-row justify-center gap-6 mb-8"
        >
          {['Multi-Language Support', 'Security Scanning', 'GitHub Integration'].map((item, i) => (
            <li key={i} className="flex items-center gap-2 text-purple-200">
              <CheckCircle size={20} className="text-accent" />
              {item}
            </li>
          ))}
        </motion.ul>

        <motion.div
          variants={itemVariants}
          className="flex flex-col sm:flex-row gap-4 justify-center"
        >
          <a
            href="https://github.com/akshatjain1252/AI-Code-Reviewer"
            target="_blank"
            rel="noopener noreferrer"
            className="px-8 py-4 bg-gradient-to-r from-purple-500 to-purple-700 rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/30 transition-all flex items-center justify-center gap-2 group"
          >
            Explore Now
            <ArrowRight className="group-hover:translate-x-1 transition-transform" size={20} />
          </a>
          <a
            href="https://github.com/akshatjain1252/AI-Code-Reviewer/blob/main/README.md"
            target="_blank"
            rel="noopener noreferrer"
            className="px-8 py-4 border border-purple-400/50 rounded-lg font-semibold hover:bg-purple-500/10 transition-all"
          >
            View Documentation
          </a>
        </motion.div>
      </motion.div>

      {/* Floating card animation */}
      <motion.div
        className="absolute bottom-20 right-20 glass-effect p-6 rounded-lg hidden lg:block max-w-xs"
        animate={{ y: [0, -10, 0] }}
        transition={{ duration: 3, repeat: Infinity }}
      >
        <p className="text-sm text-purple-200">
          <span className="text-accent font-semibold">10-Step Workflow</span> • Comprehensive analysis pipeline
        </p>
      </motion.div>
    </section>
  );
}
