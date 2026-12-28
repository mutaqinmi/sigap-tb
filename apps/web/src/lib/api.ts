import { API_URL } from '$app/env/public';
import axios from 'axios';

export const api = axios.create({ baseURL: API_URL, withCredentials: true });