'use client';

import { motion } from 'framer-motion';
import { CheckCircle, Users, Clock, TrendingUp, Shield, Lightbulb } from 'lucide-react';

const benefits = [
  {
    icon: Clock,
    title: 'Save Time',
    description: 'Automate code reviews and reduce manual review time by 80%',
  },
  {
    icon: Shield,
    title: 'Enhanced Security',
    description: 'Catch vulnerabilities and security issues before they reach production',
  },
  {
    icon: TrendingUp,
    title: 'Better Quality',
    description: 'Maintain consistent code quality standards across all projects',
  },
  {
    icon: Users,
    title: 'Team Collaboration',
    description: 'Enable better team collaboration with instant, detailed feedback',
  },
  {
    icon: Lightbulb,
    title: 'Learning Tool',
    description: 'Help junior developers learn best practices and patterns',
  },
  {
    icon: CheckCircle,
    title: 'Compliance',
    description: 'Meet regulatory requirements with comprehensive audit trails',
  },
];

export default function Benefits() {
  return (
    <section id="benefits" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
        viewport={{ once: true }}
        className="text-center mb-16"
      >
        <h2 className="text-4xl md:text-5xl font-bold mb-4 gradient-text">
          How It Will Help Your Team
        </h2>
        <p className="text-lg text-gray-400">
          Maximize productivity and code quality with intelligent automation
        </p>
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        {benefits.map((benefit, index) => {
          const Icon = benefit.icon;
          return (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
              whileHover={{ y: -10 }}
              className="glass-effect p-8 rounded-xl group"
            >
              <motion.div
                whileHover={{ scale: 1.15, rotate: -10 }}
                className="inline-flex p-4 rounded-lg bg-gradient-to-r from-purple-500/20 to-purple-700/20 mb-4 group-hover:from-purple-500/30 group-hover:to-purple-700/30 transition-all"
              >
                <Icon className="text-accent" size={28} />
              </motion.div>

              <h3 className="text-xl font-semibold text-white mb-3">
                {benefit.title}
              </h3>
              <p className="text-gray-400 leading-relaxed">
                {benefit.description}
              </p>

              <motion.div
                initial={{ scaleX: 0 }}
                whileInView={{ scaleX: 1 }}
                transition={{ duration: 0.6, delay: 0.2 }}
                className="mt-6 h-1 w-12 bg-gradient-to-r from-purple-500 to-purple-700 origin-left"
              />
            </motion.div>
          );
        })}
      </div>

      {/* Impact statistics */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.3 }}
        viewport={{ once: true }}
        className="mt-20 grid grid-cols-1 md:grid-cols-4 gap-8"
      >
        {[
          { value: '80%', label: 'Faster Reviews' },
          { value: '95%', label: 'Issue Detection' },
          { value: '50k+', label: 'Files Analyzed' },
          { value: '99.9%', label: 'Uptime' },
        ].map((stat, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, scale: 0.8 }}
            whileInView={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: index * 0.1 }}
            viewport={{ once: true }}
            className="text-center"
          >
            <p className="text-4xl font-bold gradient-text mb-2">{stat.value}</p>
            <p className="text-gray-400">{stat.label}</p>
          </motion.div>
        ))}
      </motion.div>
    </section>
  );
}
