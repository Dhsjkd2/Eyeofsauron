window.addEventListener('DOMContentLoaded', () => {
    const version = getPackageVersion()
    document.getElementById('version-label').textContent = version
    console.log('App version is', version)
})