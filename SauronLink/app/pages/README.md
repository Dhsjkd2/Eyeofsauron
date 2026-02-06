# Overview

This section details how the pages are planned out

## index.html

This page is essentially the main page that houses the detailed and simplified "previews" of all the widgets.

The workflow is to first render all of the base graphics during initialisation for stuff like the compass and line sensor, but individual callback functions will update the rest.

## connections.html

This page is simply a welcome page which allows the user to input a URL to connect to (A websocket URL). Why couldn't I have combined it into index.html? Good question, I was too lazy

## pages/widgets

This folder stores all of the javascript files related to rendering specific widgets.

## app/assets

This folder store all of the external assets used in the development of this app for example: libraries, icons (self-designed), JSON schemas.

## root

The root just stores the entry-point (main.js) and preload script (preload.js) as well as some other node modules that have been made to simplify specific system APIs (wireless.js)

# Production

To-do...