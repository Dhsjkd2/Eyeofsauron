const fs = require('fs')
const path = require('path')

window.getPackageVersion = function (){
    const packageJsonPath = 'C:/Users/PARBU/OneDrive/Documents/GitHub/Eyeofsauron/SauronLink/package.json'
    const data = fs.readFileSync(packageJsonPath, 'utf8')
    const j = JSON.parse(data)
    return j.version
}

function connect(){
    // HTTP is request/response, ping + save address
    const address = document.getElementById('http-address').value.trim();
    const url = /^https?:\/\//i.test(address) ? address : `http://${address}`;
    fetch(url + '/ping').then(response => {
        console.log('Connection successful to', address)
        window.address = address
        location.href = 'index.html'
    }).catch(error => {
        // No response
        console.error('Connection error:', error)
    })
}

window.addEventListener('DOMContentLoaded', () => {
    const version = window.getPackageVersion();
    document.getElementById('version-label').textContent = version
    console.log('App version is', version)
})