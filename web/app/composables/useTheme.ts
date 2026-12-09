export function useTheme() {
  const dark = useState('theme-dark', () => false)
  function apply() { document.documentElement.classList.toggle('dark', dark.value) }
  function init() {
    dark.value = localStorage.getItem('theme') === 'dark'
    apply()
  }
  function toggle() {
    dark.value = !dark.value
    localStorage.setItem('theme', dark.value ? 'dark' : 'light')
    apply()
  }
  return { dark, init, toggle }
}
