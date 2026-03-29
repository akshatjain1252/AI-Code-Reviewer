'use client';

import { motion } from 'framer-motion';
import { Shield, Zap, BarChart3, Code, GitBranch, Brain } from 'lucide-react';

const features = [
  {
    icon: Shield,
    title: 'Security Scanning',
    description: 'Detect hardcoded secrets, vulnerabilities, and OWASP Top 10 issues',
    gradient: 'from-red-500 to-pink-500',
  },
  {
    icon: Zap,
    title: 'Performance Analysis',
    description: 'Identify code complexity, bottlenecks, and optimization opportunities',
    gradient: 'from-yellow-500 to-orange-500',
  },
  {
    icon: BarChart3,
    title: 'Quality Metrics',
    description: 'Comprehensive scoring with A+ to F grading system',
    gradient: 'from-green-500 to-emerald-500',
  },
  {
    icon: Code,
    title: 'Multi-Language Support',
    description: 'Python, JavaScript, TypeScript, Java, and more',
    gradient: 'from-blue-500 to-cyan-500',
  },
  {
    icon: Brain,
    title: 'AI Integration',
    description: 'Claude or AWS Bedrock for deep analysis and insights',
    gradient: 'from-purple-500 to-violet-500',
  },
  {
    icon: GitBranch,
    title: 'GitHub Integration',
    description: 'Automatic PR comments and webhook support',
    gradient: 'from-indigo-500 to-purple-500',
  },
];

export default function Features() {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
      },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.5 },
    },
  };

  return (
    <section id="features" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
        viewport={{ once: true }}
        className="text-center mb-16"
      >
        <h2 className="text-4xl md:text-5xl font-bold mb-4 gradient-text">
          Powerful Features
        </h2>
        <p className="text-lg text-gray-400">
          Everything you need for comprehensive code reviews
        </p>
      </motion.div>

      <motion.div
        variants={containerVariants}
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true }}
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8"
      >
        {features.map((feature, index) => {
          const Icon = feature.icon;
          return (
            <motion.div
              key={index}
              variants={itemVariants}
              whileHover={{ y: -10 }}
              className="glass-effect p-8 rounded-xl group hover:border-purple-400/50 transition-all"
            >
              <motion.div
                whileHover={{ scale: 1.1, rotate: 10 }}
                className={`inline-flex p-3 rounded-lg bg-gradient-to-r ${feature.gradient} mb-4`}
              >
                <Icon className="text-white" size={24} />
              </motion.div>

              <h3 className="text-xl font-semibold text-white mb-3">
                {feature.title}
              </h3>
              <p className="text-gray-400">
                {feature.description}
              </p>

              <div className="mt-4 h-1 w-0 group-hover:w-full bg-gradient-to-r from-purple-500 to-purple-700 transition-all duration-300" />
            </motion.div>
          );
        })}
      </motion.div>
    </section>
  );
}
