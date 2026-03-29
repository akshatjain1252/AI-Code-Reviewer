'use client';

import { motion } from 'framer-motion';
import { ArrowDown } from 'lucide-react';

const workflowSteps = [
  {
    step: 1,
    title: 'Repository Analyzer',
    description: 'Scan repository structure and collect file metadata',
    icon: '📁',
    color: 'from-blue-500 to-blue-600',
  },
  {
    step: 2,
    title: 'Language Detector',
    description: 'Detect programming languages and frameworks',
    icon: '🔍',
    color: 'from-cyan-500 to-cyan-600',
  },
  {
    step: 3,
    title: 'Rule Engine',
    description: 'Load language-specific review rules',
    icon: '⚙️',
    color: 'from-purple-500 to-purple-600',
  },
  {
    step: 4,
    title: 'Code Parser',
    description: 'Parse files into AST, extract structures',
    icon: '🌳',
    color: 'from-violet-500 to-violet-600',
  },
  {
    step: 5,
    title: 'Security Scanner',
    description: 'SAST analysis, secret detection, vulnerabilities',
    icon: '🔐',
    color: 'from-red-500 to-red-600',
  },
  {
    step: 6,
    title: 'Quality Analyzer',
    description: 'Complexity metrics, code smells, best practices',
    icon: '⭐',
    color: 'from-yellow-500 to-yellow-600',
  },
  {
    step: 7,
    title: 'AI Reviewer',
    description: 'LLM-powered deep analysis and insights',
    icon: '🤖',
    color: 'from-pink-500 to-pink-600',
  },
  {
    step: 8,
    title: 'Scoring Engine',
    description: 'Calculate weighted quality scores',
    icon: '📊',
    color: 'from-green-500 to-green-600',
  },
  {
    step: 9,
    title: 'Report Generator',
    description: 'Generate detailed Markdown/JSON reports',
    icon: '📝',
    color: 'from-indigo-500 to-indigo-600',
  },
  {
    step: 10,
    title: 'GitHub Publisher',
    description: 'Post comments and review status to PR',
    icon: '🚀',
    color: 'from-orange-500 to-orange-600',
  },
];

export default function WorkflowVisual() {
  return (
    <section id="workflow" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
        viewport={{ once: true }}
        className="text-center mb-16"
      >
        <h2 className="text-4xl md:text-5xl font-bold mb-4 gradient-text">
          10-Step Workflow Pipeline
        </h2>
        <p className="text-lg text-gray-400">
          Comprehensive analysis from repository scanning to GitHub publishing
        </p>
      </motion.div>

      <div className="relative">
        {/* Timeline line */}
        <div className="hidden lg:block absolute left-1/2 transform -translate-x-1/2 w-1 h-full bg-gradient-to-b from-purple-500 to-purple-800 opacity-30" />

        {/* Steps grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {workflowSteps.map((step, index) => (
            <motion.div
              key={step.step}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
              className={`relative ${index % 2 === 1 ? 'md:translate-y-12' : ''}`}
            >
              <div className="glass-effect p-6 rounded-xl hover:border-purple-400/50 transition-all group">
                {/* Step number */}
                <motion.div
                  whileHover={{ scale: 1.1 }}
                  className={`inline-flex items-center justify-center w-12 h-12 rounded-lg bg-gradient-to-r ${step.color} font-bold text-white mb-4 text-lg`}
                >
                  {step.step}
                </motion.div>

                <h3 className="text-xl font-semibold text-accent mb-2">{step.title}</h3>
                <p className="text-gray-400 mb-4">{step.description}</p>

                {/* Icon */}
                <div className="text-4xl group-hover:scale-110 transition-transform">
                  {step.icon}
                </div>

                {/* Connection arrow */}
                {step.step < 10 && (
                  <motion.div
                    animate={{ y: [0, 5, 0] }}
                    transition={{ duration: 1.5, repeat: Infinity }}
                    className="hidden lg:flex absolute -bottom-12 left-1/2 transform -translate-x-1/2 text-purple-400"
                  >
                    <ArrowDown size={24} />
                  </motion.div>
                )}
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Summary box */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.3 }}
        viewport={{ once: true }}
        className="mt-16 glass-effect p-8 rounded-xl border border-purple-400/30"
      >
        <p className="text-center text-lg text-gray-200">
          Each step automatically feeds into the next, creating a comprehensive code review pipeline that detects security vulnerabilities, quality issues, and provides actionable recommendations.
        </p>
      </motion.div>
    </section>
  );
}
