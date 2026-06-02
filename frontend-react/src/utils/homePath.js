/** Post-login home route by role */
export function getHomePath(role) {
  return role === 'patient' ? '/my-studies' : '/worklist'
}
