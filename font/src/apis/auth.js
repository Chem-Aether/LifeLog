import { authRequest as request } from '@/utils/request'

// 获取验证码接口
export const captcha = () => {
    return request({
        url: '/captcha/image',
        method: 'get',
        responseType: 'blob',
        fullResponse: true,
    });
};

// 登录接口
export const login = (data) => {
    return request({
        url: '/user/login',
        method: 'post',
        data: data,
        fullResponse: true,
    });
};

export const register = (data) => {
    return request({
        url: '/user/register',
        method: 'post',
        data,
    });
};

export const isAuthInitialized = () => request({ url: '/user/initialized', method: 'get' })

export const getCurrentUser = () => {
    return request({
        url: '/user/me',
        method: 'get',
    });
};

export const updateCurrentUser = (data) => {
    return request({
        url: '/user/me',
        method: 'put',
        data,
    });
};

export const updatePassword = (data) => {
    return request({
        url: '/user/me/password',
        method: 'put',
        data,
    });
};

export const logoutCurrentSession = () => request({ url: '/user/logout', method: 'post' })
export const getFamilyMembers = () => request({ url: '/user/members', method: 'get' })
export const createFamilyMember = (data) => request({ url: '/user/members', method: 'post', data })
export const setFamilyMemberEnabled = (userId, enabled) => request({
    url: `/user/members/${userId}/enabled`,
    method: 'put',
    data: { enabled },
})
export const setFamilyMemberRole = (userId, role) => request({
    url: `/user/members/${userId}/role`,
    method: 'put',
    data: { role },
})
export const getSystemMonitor = () => request({ url: '/admin/monitor', method: 'get', silent: true })
