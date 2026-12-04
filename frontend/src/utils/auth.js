
export function getCsrfToken() {
  const csrfCookie = document.cookie
    .split(";")
    .find((cookie) =>
      cookie.trim().startsWith("csrf_refresh_token=")
    );

  if (!csrfCookie) {
    return null;
  }

  return decodeURIComponent(
    csrfCookie.trim().substring("csrf_refresh_token=".length)
  );
}


let refreshPromise = null;

export async function refreshAccessToken() {
  // Reuse an ongoing refresh request instead of sending another one.
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    const csrfToken = getCsrfToken();

    if (!csrfToken) {
      throw new Error("CSRF token not found");
    }

    const response = await fetch("http://localhost:5000/refresh", {
      method: "POST",
      credentials: "include",
      headers: {
        "X-CSRF-TOKEN": csrfToken,
      },
    });

    if (!response.ok) {
      throw new Error("Failed to refresh access token");
    }

    const data = await response.json();

    return data.access_token;
  })();

  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

export async function logoutUser() {
  const csrfToken = getCsrfToken();

  if (!csrfToken) {
    throw new Error("CSRF token not found");
  }

  const response = await fetch("http://localhost:5000/logout", {
    method: "POST",
    credentials: "include",
    headers: {
      "X-CSRF-TOKEN": csrfToken,
    },
  });

  if (!response.ok) {
    throw new Error("Logout failed");
  }

  return await response.json();
}