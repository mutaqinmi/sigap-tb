import { defineEnvVars } from '@sveltejs/kit/env';
import { z } from 'zod';

export const variables = defineEnvVars({
	// Optional while the app runs on the demo session and calls no API
	API_URL: { public: true, schema: z.string().optional() }
});
