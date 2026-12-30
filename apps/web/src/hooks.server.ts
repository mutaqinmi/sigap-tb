import type { Role, SessionUser } from "#lib/roles.ts";
import { API_URL } from "$app/env/public";
import { redirect } from "@sveltejs/kit";
import type { Handle } from "@sveltejs/kit/hooks";

type MeResponse = {
    user: SessionUser;
}

const home: Record<Role, string> = {
    programer: "/app/programer",
    laboran: "/app/laboran",
    pasien: "/app/pasien"
};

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

    const path = event.url.pathname;
    const inside = (prefix: string) => path === prefix || path.startsWith(prefix + "/");
    const user = event.locals.user;

    if (inside("/app")) {
        if (!user?.role) redirect(302, "/auth/login");

        const homeRole = Object.entries(home).some(
            ([role, prefix]) => role !== user.role && inside(prefix)
        );

        if (path === "/app" || homeRole) redirect(302, home[user.role]);
    }

    if (inside("/auth") && user?.role) {
        redirect(302, home[user.role]);
    }

    return resolve(event);
}