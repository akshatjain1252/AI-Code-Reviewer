import './globals.css'

export const metadata = {
  title: 'AI Code Review Automation',
  description: 'Automated AI-powered code review system with LangGraph and Claude',
}

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="bg-dark">
        {children}
      </body>
    </html>
  )
}
