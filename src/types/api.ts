export interface ApiResponse<T = unknown> {

    success: boolean;

    message: string;

    data?: T;

}

export interface PaginatedResponse<T> {

    success: boolean;

    message: string;

    data: T[];

    total: number;

    page: number;

    page_size: number;

}