import axios from "axios";
import { API } from "@/constants/api";
import { STORAGE } from "@/constants/storage";

const api = axios.create({
    baseURL: `${API.BASE_URL}/api`,
    headers: {
        "Content-Type": "application/json",
    },

});



// -------------------------
// Request Interceptor
// -------------------------cd fr

api.interceptors.request.use(
    (config) => {
        if (typeof window !== "undefined") {

            const token = localStorage.getItem(
                STORAGE.ACCESS_TOKEN
            );

            if (token) {
                config.headers.Authorization =
                    `Bearer ${token}`;
            }
        }
        return config;
    },
    (error) => Promise.reject(error)
);



// -------------------------
// Response Interceptor
// -------------------------

api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (
            error.response?.status === 401
        ) {
            console.error(
                "Unauthorized request."
            );
            // Later:
            // Refresh Token
        }
        return Promise.reject(error);
    }
);

export default api;