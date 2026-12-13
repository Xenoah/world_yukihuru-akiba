import {buildSync} from 'esbuild'
import fs from 'node:fs'
const js=buildSync({entryPoints:['src/main.js'],bundle:true,minify:true,write:false,legalComments:"inline",charset:"utf8"}).outputFiles[0].text
const html=fs.readFileSync("src/page.html","utf8").replace("FONTDATA",fs.readFileSync("src/JP.woff").toString("base64")).replace('/*GAME*/',()=>js.replaceAll('</script','<\\/script'))
fs.writeFileSync('index.html',html)
