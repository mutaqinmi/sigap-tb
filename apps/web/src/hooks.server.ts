import type { SessionUser } from "#lib/roles.ts";
import { API_URL } from "$app/env/public";
import type { Handle } from "@sveltejs/kit/hooks";

export const handle: Handle = async ({ event, resolve }) => {
    const token = event.cookies.get("access_token");

    if (token) {
        const res = await event.fetch(`${API_URL}/auth/me`, {
            headers: {
                cookie: `access_token=${token}`
            }
        });
        if(res.ok) event.locals.user = (await res.json()) as SessionUser;
    }

    return await resolve(event);
}