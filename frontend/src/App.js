import React, { useEffect, useState, useCallback, useMemo } from 'react';
import UploadForm from './components/UploadForm';
import AuthForm from './components/AuthForm';
import ErrorBoundary from './components/ErrorBoundary';
import { supabase } from './supabaseClient';

/**
 * Optimized App component with proper React hooks and error handling.
 * Improvements:
 * - useCallback for memoized functions
 * - useMemo for computed values
 * - Error boundary for crash protection
 * - Proper cleanup in useEffect
 */
function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  // Memoized logo source computation
  const logoSrc = useMemo(() => {
    const envLogo = process.env.REACT_APP_LOGO_URL?.trim();
    return envLogo || `${process.env.PUBLIC_URL}/logo.jpeg`;
  }, []);

  // Check if this is a recovery/reset password flow
  const isRecoveryFlow = useMemo(() => {
    return typeof window !== 'undefined' && 
           window.location.hash.includes('type=recovery');
  }, []);

  // Memoized logout handler
  const handleLogout = useCallback(async () => {
    try {
      await supabase.auth.signOut();
      setIsLoggedIn(false);
    } catch (error) {
      console.error('Logout failed:', error);
      // Force logout on client side even if API fails
      setIsLoggedIn(false);
    }
  }, []);

  // Memoized login success handler
  const handleAuthSuccess = useCallback(() => {
    setIsLoggedIn(true);
  }, []);

  // Auth state management with Supabase
  useEffect(() => {
    let mounted = true;
    let subscription = null;

    const initAuth = async () => {
      try {
        // Don't sign out if user is in recovery flow
        if (!isRecoveryFlow) {
          await supabase.auth.signOut();
          if (mounted) {
            setIsLoggedIn(false);
          }
        }

        // Listen to auth state changes
        const { data } = supabase.auth.onAuthStateChange((event, session) => {
          if (!mounted) return;
          
          console.log('Auth state changed:', event);
          setIsLoggedIn(!!session);
        });

        subscription = data?.subscription;

      } catch (error) {
        console.error('Auth initialization error:', error);
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    };

    initAuth();

    // Cleanup function
    return () => {
      mounted = false;
      subscription?.unsubscribe?.();
    };
  }, [isRecoveryFlow]);

  // Show loading state during initialization
  if (isLoading) {
    return (
      <div className="App" style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        backgroundColor: '#0f1220'
      }}>
        <div style={{ textAlign: 'center', color: '#fff' }}>
          <div style={{ fontSize: '24px', marginBottom: '10px' }}>⚡</div>
          <div>Loading Invoice Intelligence...</div>
        </div>
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="App">
        {!isLoggedIn ? (
          <div 
            className="auth-wrapper" 
            style={{
              backgroundImage: `linear-gradient(135deg, rgba(15,18,32,0.8), rgba(20,24,43,0.85)), url(${logoSrc})`,
              backgroundPosition: 'left center',
              backgroundRepeat: 'no-repeat',
              backgroundSize: 'auto 100%'
            }}
          >
            <AuthForm onAuthed={handleAuthSuccess} />
          </div>
        ) : (
          <div>
            <div className="topbar">
              <div className="logo">
                <img 
                  src={logoSrc} 
                  alt="Company Logo" 
                  className="brand-logo"
                  onError={(e) => {
                    // Fallback if logo fails to load
                    e.target.style.display = 'none';
                  }}
                />
              </div>
              <button 
                className="btn" 
                onClick={handleLogout}
                aria-label="Logout"
              >
                Log Out
              </button>
            </div>
            <UploadForm />
          </div>
        )}
      </div>
    </ErrorBoundary>
  );
}

export default App;
