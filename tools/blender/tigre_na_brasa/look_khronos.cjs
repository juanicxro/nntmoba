/* Executar com gltf-validator no NODE_PATH. O validador lê o binário do disco. */
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const validator = require('gltf-validator')
async function main(){
  const glb = fs.readFileSync(process.argv[2])
  const data = await validator.validateBytes(new Uint8Array(glb),{
    uri:path.basename(process.argv[2]),writeTimestamp:false,maxIssues:200
  })
  data.sha256=crypto.createHash('sha256').update(glb).digest('hex')
  if (process.argv[3]) fs.writeFileSync(process.argv[3],JSON.stringify(data,null,2),{flag:'wx'})
  const {numErrors,numWarnings,numInfos,numHints,messages}=data.issues
  console.log({numErrors,numWarnings,numInfos,numHints,sha256:data.sha256})
  console.log(messages.filter(m=>m.severity<2).slice(0,10))
  if(numErrors) process.exitCode=1
}
main().catch(err=>{console.error(err);process.exitCode=1})

