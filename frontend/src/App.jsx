
import { useState } from "react";
import Login from "./Login";
import Signup from "./Signup";
import Chat from "./Chat";

function App() {
  const [token, setToken] = useState(null);
  const [isSignup, setIsSignup] = useState(false);

  const handleLogin = (accessToken) => {
    setToken(accessToken);
  };

  const handleSignup = (accessToken) => {
    setToken(accessToken);
  };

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
