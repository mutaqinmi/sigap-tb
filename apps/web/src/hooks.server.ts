import type { SessionUser } from "#lib/roles.ts";
import { API_URL } from "$app/env/public";
import type { Handle } from "@sveltejs/kit/hooks";

type MeResponse = {
    user: SessionUser;
}

export const handle: Handle = async ({ event, resolve }) => {
    event.locals.user = null;
    const token = event.cookies.get("access_token");

    if (token) {
        try {
            const res = await event.fetch(`${API_URL}/auth/me`, {
                headers: {
                    cookie: `access_token=${token}`
                }
            });
            const data: MeResponse = await res.json() as MeResponse;
            if(res.ok) event.locals.user = data.user;
        } catch (e) {
            console.error(e);
        }
    }

    return resolve(event);
}