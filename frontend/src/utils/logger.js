/**
 * 日志工具 - 生产环境自动隐藏详细错误信息
 */

const isDev = import.meta.env.DEV

export const logger = {
  /**
   * 开发环境输出错误详情，生产环境静默
   * @param {string} message - 错误描述
   * @param {Error} error - 错误对象（可选）
   */
  error(message, error) {
    if (isDev) {
      console.error(message, error)
    }
  },

  /**
   * 开发环境输出警告，生产环境静默
   * @param {string} message - 警告描述
   * @param {*} data - 附加数据（可选）
   */
  warn(message, data) {
    if (isDev) {
      console.warn(message, data)
    }
  },

  /**
   * 开发环境输出日志，生产环境静默
   * @param {string} message - 日志描述
   * @param {*} data - 附加数据（可选）
   */
  info(message, data) {
    if (isDev) {
      console.log(message, data)
    }
  },
}
