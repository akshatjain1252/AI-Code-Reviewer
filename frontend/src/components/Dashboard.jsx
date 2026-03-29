'use client';

import { motion } from 'framer-motion';
import { TrendingUp, AlertCircle, CheckCircle2, Zap } from 'lucide-react';

const metrics = [
  {
    label: 'Code Quality',
    value: '94%',
    icon: CheckCircle2,
    color: 'from-green-500 to-emerald-600',
    trend: '+5%',
  },
  {
    label: 'Security Score',
    value: '98%',
    icon: AlertCircle,
    color: 'from-red-500 to-pink-600',
    trend: '+8%',
  },
  {
    label: 'Performance',
    value: '87%',
    icon: Zap,
    color: 'from-yellow-500 to-orange-600',
    trend: '+3%',
  },
  {
    label: 'Best Practices',
    value: '92%',
    icon: TrendingUp,
    color: 'from-blue-500 to-cyan-600',
    trend: '+12%',
  },
];

const recentFiles = [
  { name: 'api_handler.py', issues: 2, grade: 'A+', type: 'Python' },
  { name: 'utils.js', issues: 1, grade: 'A', type: 'JavaScript' },
  { name: 'config.yaml', issues: 0, grade: 'A+', type: 'YAML' },
  { name: 'middleware.ts', issues: 3, grade: 'B+', type: 'TypeScript' },
];

export default function Dashboard() {
  return (
    <section id="dashboard" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
        viewport={{ once: true }}
        className="text-center mb-16"
      >
        <h2 className="text-4xl md:text-5xl font-bold mb-4 gradient-text">
          Interactive Dashboard
        </h2>
        <p className="text-lg text-gray-400">
          Real-time metrics and insights from your code reviews
        </p>
      </motion.div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
        {metrics.map((metric, index) => {
          const Icon = metric.icon;
          return (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
              whileHover={{ y: -5 }}
              className="glass-effect p-6 rounded-lg group hover:border-purple-400/50 transition-all"
            >
              <div className="flex items-start justify-between mb-4">
                <motion.div
                  whileHover={{ scale: 1.1 }}
                  className={`p-3 rounded-lg bg-gradient-to-r ${metric.color}`}
                >
                  <Icon className="text-white" size={24} />
                </motion.div>
                <span className="text-green-400 text-sm font-semibold">
                  {metric.trend}
                </span>
              </div>

              <h3 className="text-gray-400 text-sm mb-1">{metric.label}</h3>
              <motion.p
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                transition={{ duration: 0.8, delay: 0.2 }}
                className="text-3xl font-bold gradient-text"
              >
                {metric.value}
              </motion.p>

              <div className="mt-4 h-1 bg-gradient-to-r from-purple-500/20 to-purple-700/20 rounded-full overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  whileInView={{ width: metric.value }}
                  transition={{ duration: 1.5 }}
                  className={`h-full bg-gradient-to-r ${metric.color}`}
                />
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Recent Files Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.2 }}
        viewport={{ once: true }}
        className="glass-effect rounded-lg overflow-hidden"
      >
        <div className="p-6 border-b border-purple-400/20">
          <h3 className="text-xl font-semibold text-white">Recent Analyses</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-purple-400/10">
                <th className="px-6 py-3 text-left text-sm font-semibold text-purple-300">File Name</th>
                <th className="px-6 py-3 text-left text-sm font-semibold text-purple-300">Type</th>
                <th className="px-6 py-3 text-center text-sm font-semibold text-purple-300">Issues</th>
                <th className="px-6 py-3 text-center text-sm font-semibold text-purple-300">Grade</th>
              </tr>
            </thead>
            <tbody>
              {recentFiles.map((file, index) => (
                <motion.tr
                  key={index}
                  initial={{ opacity: 0 }}
                  whileInView={{ opacity: 1 }}
                  transition={{ duration: 0.5, delay: index * 0.1 }}
                  viewport={{ once: true }}
                  className="border-b border-purple-400/10 hover:bg-purple-500/5 transition-colors"
                >
                  <td className="px-6 py-4 text-sm font-medium text-white">{file.name}</td>
                  <td className="px-6 py-4 text-sm">
                    <span className="px-3 py-1 rounded-full bg-purple-500/20 text-purple-300 text-xs font-medium">
                      {file.type}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-center">
                    <span className={file.issues === 0 ? 'text-green-400' : 'text-yellow-400'}>
                      {file.issues}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-center font-bold text-accent">
                    {file.grade}
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>
    </section>
  );
}
