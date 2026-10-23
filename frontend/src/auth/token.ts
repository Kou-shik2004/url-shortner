// The access token lives only in this variable: not in localStorage or a cookie, so a script on
// the page cannot read it from storage and it is gone when the tab closes. The refresh token is
// an httpOnly cookie the browser handles; JavaScript never sees it.
let accessToken: string | undefined

export const getAccessToken = () => accessToken

export function setAccessToken(token: string | undefined) {
  accessToken = token
}
