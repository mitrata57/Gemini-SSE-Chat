
import { useState } from "react";

function Signup({ onSignup , onSwitch }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const handleSignup = async (e) => {
    e.preventDefault();

    setError("");
    setIsLoading(true);

    try {
      const response = await fetch("http://localhost:5000/signup", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          username: username,
          password: password
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Signup failed");
      }

      onSignup(data.access_token);

    } catch (error) {
      setError(error.message);

    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-container">
      <h1>Create Account</h1>
      <p>Sign up to start using All Rounder</p>

      <form onSubmit={handleSignup}>
        <input
          type="text"
          placeholder="Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />

        <div className="password-field">
            <input
                type={showPassword ? "text" : "password"}
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
            />

            <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="eye-button"
            >
                {showPassword ? "🙈" : "👁"}
            </button>
        </div>

        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={isLoading}>
          {isLoading ? "Creating account..." : "Sign Up"}
        </button>
      </form>
      <p>
            Already have an account?{" "}
            <button type="button" onClick={onSwitch}>
                Login
            </button>
         </p>
    </div>
  );
}

export default Signup;
