import {
  CognitoUserPool,
  CognitoUser,
  AuthenticationDetails,
  type CognitoUserSession,
} from "amazon-cognito-identity-js";

// Cognito User Pool — IDs are public by design (they ship in the SPA bundle).
const userPoolId = import.meta.env.VITE_COGNITO_USER_POOL_ID as string;
const clientId = import.meta.env.VITE_COGNITO_CLIENT_ID as string;
if (!userPoolId || !clientId) {
  throw new Error(
    "Missing Cognito config: set VITE_COGNITO_USER_POOL_ID and VITE_COGNITO_CLIENT_ID in .env",
  );
}

const pool = new CognitoUserPool({ UserPoolId: userPoolId, ClientId: clientId });

export type SignInResult =
  | { status: "OK"; session: CognitoUserSession }
  | { status: "NEW_PASSWORD_REQUIRED"; user: CognitoUser };

/** Authenticate with email + password (SRP under the hood). */
export function signIn(email: string, password: string): Promise<SignInResult> {
  return new Promise((resolve, reject) => {
    const user = new CognitoUser({ Username: email, Pool: pool });
    const details = new AuthenticationDetails({ Username: email, Password: password });
    user.authenticateUser(details, {
      onSuccess: (session) => resolve({ status: "OK", session }),
      onFailure: (err) => reject(err),
      // Admin-created users must set their own password on first sign-in.
      newPasswordRequired: () => resolve({ status: "NEW_PASSWORD_REQUIRED", user }),
    });
  });
}

/** Finish the first-login challenge by setting a permanent password. */
export function completeNewPassword(
  user: CognitoUser,
  newPassword: string,
): Promise<CognitoUserSession> {
  return new Promise((resolve, reject) => {
    user.completeNewPasswordChallenge(
      newPassword,
      {},
      {
        onSuccess: (session) => resolve(session),
        onFailure: (err) => reject(err),
      },
    );
  });
}

/** Restore a stored session (tokens live in localStorage). null if none/expired. */
export function restoreSession(): Promise<CognitoUserSession | null> {
  return new Promise((resolve) => {
    const user = pool.getCurrentUser();
    if (!user) return resolve(null);
    user.getSession((err: Error | null, session: CognitoUserSession | null) => {
      resolve(err || !session?.isValid() ? null : session);
    });
  });
}

/**
 * A valid ID token for `Authorization: Bearer` headers. `getSession` transparently
 * refreshes the ID/access token via the refresh token when they have expired, so
 * callers always get a fresh JWT. Returns null if there is no valid session.
 */
export function getIdToken(): Promise<string | null> {
  return new Promise((resolve) => {
    const user = pool.getCurrentUser();
    if (!user) return resolve(null);
    user.getSession((err: Error | null, session: CognitoUserSession | null) => {
      resolve(err || !session?.isValid() ? null : session.getIdToken().getJwtToken());
    });
  });
}

export function signOut(): void {
  pool.getCurrentUser()?.signOut();
}
