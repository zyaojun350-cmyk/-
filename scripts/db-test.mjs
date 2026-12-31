import {PGlite} from '@electric-sql/pglite'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
const db=new PGlite()
await db.exec(readFileSync('backend/schema.sql','utf8').replace(/CREATE EXTENSION[^;]*;/g,''))
for await(const line of createInterface({input:process.stdin})){
 try{const [q,p]=JSON.parse(line);console.log(JSON.stringify((await db.query(q,p)).rows))}
 catch(e){console.log(JSON.stringify({error:e.message}))}
}
