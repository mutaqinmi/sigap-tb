import { defineEnvVars } from '@sveltejs/kit/env';
import { z } from 'zod';

export const variables = defineEnvVars({
	API_URL: { public: false, schema: z.string().optional() }
});
