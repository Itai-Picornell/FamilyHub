import { defineStore } from "pinia";
import type { CognitoUser, CognitoUserSession } from "amazon-cognito-identity-js";
import { signIn, completeNewPassword, restoreSession, signOut, getIdToken } from "@/lib/cognito";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    email: "",
    idToken: "", // JWT sent to pwa-api as Bearer token
    isAuthenticated: false,
  }),
  actions: {
    _apply(session: CognitoUserSession) {
      const id = session.getIdToken();
      this.idToken = id.getJwtToken();
      this.email = (id.payload.email as string) ?? "";
      this.isAuthenticated = true;
    },

    /** Called once on app start to restore a persisted session. */
    async restore() {
      const session = await restoreSession();
      if (session) this._apply(session);
    },

    /** Returns the CognitoUser if a new password is required, else null. */
    async login(email: string, password: string): Promise<CognitoUser | null> {
      const res = await signIn(email, password);
      if (res.status === "OK") {
        this._apply(res.session);
        return null;
      }
      return res.user; // caller must collect a new password
    },

    async setNewPassword(user: CognitoUser, newPassword: string) {
      this._apply(await completeNewPassword(user, newPassword));
    },

    /**
     * Fresh ID token for the API layer's `Authorization` header. Auto-refreshes
     * via the refresh token when the cached token has expired. Returns "" if the
     * session is gone (caller should treat it as logged out).
     */
    async freshIdToken(): Promise<string> {
      const token = await getIdToken();
      if (token) {
        this.idToken = token;
        return token;
      }
      this.$reset();
      return "";
    },

    logout() {
      signOut();
      this.$reset();
    },
  },
});
