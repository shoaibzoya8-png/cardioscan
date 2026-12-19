import './globals.css'
import Footer from '@/components/Footer'
import Navbar from '@/components/Navbar'
import { AuthProvider } from '@/hooks/useAuth'

export const metadata = {
  title: { default: 'CardioScan — ECG Arrhythmia Detection', template: '%s · CardioScan' },
  description: 'Upload ECG heartbeats and classify arrhythmias with a Random Forest model trained on MIT-BIH.',
  icons: { icon: '/favicon.svg' },
}

// Server Component: only the shell. Navbar and AuthProvider are Client Components ('use client').
export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet" />
      </head>
      <body>
        <AuthProvider>
          <div className="app">
            <Navbar />
            <main>{children}</main>
            <Footer />
          </div>
        </AuthProvider>
      </body>
    </html>
  )
}
