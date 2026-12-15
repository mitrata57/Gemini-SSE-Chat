
import { useState, useEffect } from "react";
import Login from "./Login";
import Signup from "./Signup";
import Chat from "./components/Chat";
import { refreshAccessToken } from "./utils/auth";

function App() {
  const [token, setToken] = useState(null);
  const [isSignup, setIsSignup] = useState(false);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);

  useEffect(() => {
    const checkAuthentication = async () => {
      try {
        console.log("Checking authentication...");

        const newAccessToken = await refreshAccessToken();

        console.log("Authentication successful!");

        setToken(newAccessToken);
      } catch (error) {
        console.error("Authentication check failed:", error);
        setToken(null);
      } finally {
        setIsCheckingAuth(false);
      }
    };

    checkAuthentication();
  }, []);

  const handleLogin = (accessToken) => {
    setToken(accessToken);
  };

  const handleSignup = (accessToken) => {
    setToken(accessToken);
  };

  if (isCheckingAuth) {
    return <p>Checking authentication...</p>;
  }

  if (!token) {
    if (isSignup) {
      return (
        <Signup
          onSignup={handleSignup}
          onSwitch={() => setIsSignup(false)}
        />
      );
    }

    return (
      <Login
        onLogin={handleLogin}
        onSwitch={() => setIsSignup(true)}
      />
    );
  }

  return (
    <Chat
      token={token}
      onLogout={() => setToken(null)}
    />
  );
}

export default App;
