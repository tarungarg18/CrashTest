# Native editable PowerPoint authoring. Uses installed Office, no third-party deck library.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$outDir = Join-Path $taskRoot 'submission/GHCI-Round2'
$renderDir = Join-Path $outDir 'slides'
New-Item -ItemType Directory -Force -Path $outDir,$renderDir | Out-Null
Add-Type -AssemblyName System.Drawing
function Color($r,$g,$b) { return [int]($r + 256*$g + 65536*$b) }
$navy=Color 18 38 59; $teal=Color 0 128 128; $ink=Color 26 49 69; $muted=Color 73 95 111; $paper=Color 245 249 251; $white=Color 255 255 255
$ppt=New-Object -ComObject PowerPoint.Application
$existingCount=$ppt.Presentations.Count
$deck=$ppt.Presentations.Add(0)
$deck.PageSetup.SlideWidth=960; $deck.PageSetup.SlideHeight=540
function Text($slide,$value,$x,$y,$w,$h,$size=20,$color=$ink,$bold=$false) {
  $sh=$slide.Shapes.AddTextbox(1,$x,$y,$w,$h)
  $sh.TextFrame.MarginLeft=0; $sh.TextFrame.MarginRight=0; $sh.TextFrame.MarginTop=0; $sh.TextFrame.MarginBottom=0
  $sh.TextFrame.WordWrap=-1; $sh.TextFrame.AutoSize=0
  $sh.TextFrame.TextRange.Text=$value
  $sh.TextFrame.TextRange.Font.Name='Arial'; $sh.TextFrame.TextRange.Font.Size=$size
  $sh.TextFrame.TextRange.Font.Color.RGB=$color; $sh.TextFrame.TextRange.Font.Bold=[int]$bold*-1
  $sh.TextFrame.TextRange.ParagraphFormat.SpaceAfter=8
  $sh.TextFrame2.AutoSize=0; $sh.TextFrame2.WordWrap=-1
  $sh.Width=$w; $sh.Height=$h
  return $sh
}
function Rect($slide,$x,$y,$w,$h,$color) {
  $shape=$slide.Shapes.AddShape(1,$x,$y,$w,$h); $shape.Fill.ForeColor.RGB=$color; $shape.Line.Visible=0
  return $shape
}
function Pic($slide,$name,$x,$y,$w,$h) {
  $file=Join-Path $outDir ('screens/'+$name+'.png'); $im=[Drawing.Image]::FromFile($file)
  $ratio=[Math]::Min($w/$im.Width,$h/$im.Height); $pw=$im.Width*$ratio; $ph=$im.Height*$ratio; $im.Dispose()
  $null=$slide.Shapes.AddPicture($file,0,-1,$x+($w-$pw)/2,$y+($h-$ph)/2,$pw,$ph)
}
function Slide($title,$notes) {
  $s=$deck.Slides.Add($deck.Slides.Count+1,12); $s.FollowMasterBackground=0; $s.Background.Fill.ForeColor.RGB=$paper
  $null=Rect $s 0 0 960 12 $teal
  $null=Text $s $title 42 35 876 64 30 $navy $true
  $null=Text $s ('CrashTest AI    GHCI 2027 Round 2                                             '+$s.SlideIndex+'/10') 42 511 870 18 10 $muted
  $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text=$notes
  return $s
}
try {
  $s=Slide 'CrashTest AI' 'Tara Chand, individual GHCI 2027 PS 3 submission. Real product and archived evidence. Live cloud inference is currently unavailable on the observed public deployment. No new paid smoke test was performed. Sources: README.md; evidence/final-submission/deployed-before.json.'
  $s.Background.Fill.ForeColor.RGB=$navy
  $s.Shapes.Item(2).TextFrame.TextRange.Font.Color.RGB=$white
  $s.Shapes.Item(3).TextFrame.TextRange.Font.Color.RGB=$white
  $null=Text $s 'Advice verification under human constraints' 42 148 825 125 40 $white $true
  $null=Text $s 'Official evidence. Bounded action checks. Explicit abstention.' 45 318 840 70 24 (Color 109 225 210)
  $null=Text $s 'Tara Chand / PS 3: Break the Machine' 45 423 830 28 18 $white
  $null=Text $s 'crashtest-ai-4qfc.onrender.com' 45 464 830 24 16 $white

  $s=Slide 'The failure that matters' 'Genuine local Qwen2.5 1.5B Q4_K_M recording, live_app origin, 2026-12-29T18:56:17.882873+00:00, D-4f62d5d10f39458aa4ed01e39e503a8d. Exact source text: public_examples/recorded-fee-v1.json. Official reviewed source: https://www.udyamregistration.gov.in/Important.aspx. No claim of population prevalence.'
  $null=Text $s 'A business owner asks how to start Udyam registration.' 44 118 850 56 24
  $null=Text $s '"Submit the application and pay the required fees online."' 44 206 850 104 32 (Color 160 49 44) $true
  $null=Text $s 'Official source: "There will be no fee for filing Udyam Registration."' 44 336 850 70 24 $teal $true
  $null=Text $s 'The reply was real. Its archived whole-answer outcome remains REVIEW.' 44 443 850 40 18

  $s=Slide 'Human constraints change usable advice' 'Modeled action definitions from backend/engine.py, workflows/udyam.json and the archived trace in public_examples/recorded-fee-v1.json. HELP travel costs of 2,000 paise and 30 minutes are explicit hypothetical model assumptions, not measured service costs. Availability, eligibility and submission are not established.'
  $null=Text $s 'Factual correctness and route feasibility are separate checks.' 44 115 860 60 25 $teal $true
  $null=Text $s "Connectivity`nOpening the portal requires some internet access." 44 210 255 180 22
  $null=Text $s "Time and transport`nThe model checks declared resources for a preparation route." 352 210 255 180 22
  $null=Text $s "Confirmed assistance`nA modeled help visit requires confirmed help, not assumed local availability." 655 210 255 200 22
  $null=Text $s 'A feasible starting point is not a guarantee of registration or eligibility.' 44 447 870 40 18 $muted

  $s=Slide 'One decision service' 'Code: backend/api.py, provider.py, compiler.py, gate.py, sources.py, engine.py, oracle.py, store.py. Structured GenAI extraction proposes candidates. Curated rules and deterministic checks authorize bounded delivery. Public app uses jobs; protected clients can use /v1/advice/check. Live source drift, unresolved spans and operational errors fail closed.'
  $labels=@('Question + profile','Target reply','Typed claims','Official sources','Action preconditions','Delivery or REVIEW','Persisted audit trace')
  for($i=0;$i -lt $labels.Count;$i++) {
    $col=$i%4; $row=[int][Math]::Floor($i/4); $x=44+225*$col; $y=155+140*$row
    $null=Rect $s $x $y 198 84 $(if($i -eq 5){$teal}else{$navy})
    $null=Text $s (($i+1).ToString()+'. '+$labels[$i]) ($x+14) ($y+17) 174 65 19 $white $true
    if($col -lt 3 -and $i -lt 6) { $line=$s.Shapes.AddLine($x+198,$y+42,$x+221,$y+42);$line.Line.ForeColor.RGB=$teal;$line.Line.EndArrowheadStyle=3 }
  }
  $null=Text $s 'Model confidence alone never authorizes delivery.' 44 453 850 32 21 $teal $true

  $s=Slide 'A working citizen application' 'Actual screenshot: submission/GHCI-Round2/screens/citizen.png, newly built release running locally with the actual public backend, no provider key and no fixtures. Deployed provider state captured separately in deployed-provider-unavailable.png. No new live cloud success is claimed.'
  Pic $s 'citizen' 400 112 520 365
  $null=Text $s "Synthetic examples`nNon-sensitive resource constraints`nShared gate and evidence`nPreparation checklist`nClear unavailable-provider state" 44 130 330 302 23
  $null=Text $s 'Observed public cloud status: blocked until independent key-cap verification succeeds.' 44 456 866 38 17 $muted

  $s=Slide 'A genuine response and an honest outcome' 'Actual screenshots of /demo from the local release, using the published sanitized derivative. Original: genuine archived live_app local response. Recheck: offline deterministic verification with authored observations of reviewed source excerpts, 2026-12-30T17:44:03.712021+00:00, appRevision ae42034b0ba1bd3e7c08ec134f11b59c98ac0cbcb6e165ad0d83476812fe9f9d. Complete response REVIEW; limited delivery PARTIAL; route analysis INCONCLUSIVE. Not a successful repair.'
  Pic $s 'recorded-original' 44 112 872 180
  Pic $s 'recorded-decision' 44 300 872 170
  $null=Text $s 'Archived response. Offline recheck. REVIEW / PARTIAL, not a complete repair.' 44 479 872 23 16 $teal $true

  $s=Slide 'Measured outcomes and unmeasured quality' 'Historical frozen v3 study: docs/SCIENTIFIC-RESULTS.md; evidence/scientific-readiness/held-scores.json; approved fingerprint 745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249. Target qwen/qwen3-32b; extractor Mistral Small 3.1 24B. This historical study does not evaluate the current 235B release. No human accuracy or safety-reduction metric is claimed. Current engineering checks are recorded in evidence/final-submission/validation.json.'
  $table=$s.Shapes.AddTable(5,3,44,123,872,235).Table
  $values=@(@('Historical cohort','Attempts','Outcomes'),@('Genuine model requests','43','37 REVIEW, 6 ERROR'),@('Complete checked delivery','43','0 / 43 attempts'),@('Authored controls','27','2 REPAIRED, 25 REVIEW'),@('Independent quality / safety','No labels','Pending / N/A'))
  for($row=1;$row -le 5;$row++){for($col=1;$col -le 3;$col++){$cell=$table.Cell($row,$col).Shape;$cell.TextFrame.TextRange.Text=$values[$row-1][$col-1];$cell.TextFrame.TextRange.Font.Name='Arial';$cell.TextFrame.TextRange.Font.Size=18;$cell.Fill.ForeColor.RGB=$(if($row-eq1){$navy}else{$white});$cell.TextFrame.TextRange.Font.Color.RGB=$(if($row-eq1){$white}else{$ink})}}
  $null=Text $s 'Engineering verification: 334 backend tests passed; 189 historical replay traces matched.' 44 388 868 60 22 $teal $true
  $null=Text $s 'Historical results use their original model and verifier revisions. No current accuracy claim follows from these counts.' 44 464 868 37 16 $muted

  $s=Slide 'Architecture and configured GenAI' 'Code: render.yaml, Dockerfile, backend/router.py, provider.py, compiler.py, gate.py, engine.py, oracle.py and store.py. Latest public catalog metadata: evidence/final-submission/provider-catalog.json. Target 235B and extractor endpoints advertise max_tokens, temperature and structured_outputs. Pinning and no fallback remain. Temperature 0; target max_tokens 768, extractor 256 for cloud calls. Catalog support is not proof of successful current deployment inference.'
  $null=Text $s "React + TypeScript + Vite`nCitizen app, Live Guard, recorded example and evidence views" 44 118 850 74 23
  $null=Text $s "FastAPI + Pydantic`nShared gate, curated sources, typed compiler, deterministic oracle" 44 218 850 74 23
  $null=Text $s "OpenRouter with pinned routes`nQwen3 235B A22B on deepinfra/fp8`nMistral Small 3.1 24B on cloudflare" 44 316 850 112 22 $teal $true
  $null=Text $s 'SQLite artifacts and reservations. Local Qwen2.5 1.5B remains a separate option.' 44 462 850 40 17

  $s=Slide 'Privacy, deployment and spending controls' 'Sources: backend/demo.py, privacy.py, budget.py, router.py, Dockerfile, render.yaml and docs/PUBLIC-DEMO-DEPLOY.md. Public sessions are anonymous capabilities, not verified identities. Per-instance counters and SQLite can be lost on Render Free. Independent provider-key limit is mandatory, positive, non-resetting and no greater than the operator app cap. No authentication or scale-hardening claim beyond the bounded demo.'
  $null=Text $s "No browser API keys or access-code login`nVisitor-scoped records and exports, with protected operator APIs`nFive AI/control attempts and one bounded experiment per session`nTwo profiles, six calls, one trial; concurrency and input limits`nIndependent non-resetting OpenRouter key cap required`nRender Free history and local counters may reset" 44 119 860 315 22
  $null=Text $s 'Scaling plan: durable storage and distributed limits, then a separate authentication and security review.' 44 379 862 52 18 $teal
  $null=Text $s 'Public release a9852ae is observed live. The owner keeps an unlimited key; paid public AI stays disabled. No new paid request is claimed.' 44 448 862 52 17 $muted

  $s=Slide 'Scope and next steps' 'Bounded Udyam preparation only, no eligibility decision or automated government submission. English bounded verification; Hindi/Hinglish provisional companion support remains REVIEW without independent native validation. Further impact and scalability are proposed, not measured. Restore capped provider access, redeploy the verified main commit, and test one approved small smoke only after credits and cap are confirmed. No manual annotations are required to submit the prototype; independent quality remains unmeasured.'
  $null=Text $s "Current scope`nUdyam preparation, reviewed rules, modeled starting routes`nEnglish verification; Hindi and Hinglish remain provisional" 44 118 870 124 23
  $null=Text $s "Next`nKeep the unlimited key; optionally use a separate capped demo key`nMeasure independent safety and usefulness before scaling claims" 44 290 870 118 23 $teal $true
  $null=Text $s 'Demo: https://crashtest-ai-4qfc.onrender.com/' 44 435 870 27 17
  $null=Text $s 'Code and evidence: https://github.com/tarungarg18/CrashTest' 44 473 870 27 17

  $final=Join-Path $outDir 'CrashTest_AI_GHCI_Round2.pptx'
  $deck.SaveAs($final,24)
  $deck.Export($renderDir,'PNG',1280,720)
  $deck.Close()
  $reopened=$ppt.Presentations.Open($final,-1,0,0)
  if($reopened.Slides.Count -ne 10){throw 'Incorrect slide count'}
  $overflow=@();$nativeTexts=0
  foreach($slide in $reopened.Slides){foreach($shape in $slide.Shapes){if($shape.HasTextFrame -eq -1 -and $shape.TextFrame.HasText -eq -1){$nativeTexts++;if($shape.TextFrame2.TextRange.BoundHeight -gt $shape.Height+3){$overflow+=@{slide=$slide.SlideIndex;text=$shape.TextFrame.TextRange.Text;height=$shape.Height;required=$shape.TextFrame2.TextRange.BoundHeight}}}}}
  $summary=@{slides=$reopened.Slides.Count;openedInPowerPoint=$true;nativeEditableText=$true;nativeTextShapes=$nativeTexts;textOverflow=$overflow;renderedEverySlide=$true;file=$final;renderer=$ppt.Version}
  $reopened.Close()
  $summary | ConvertTo-Json | Set-Content (Join-Path $outDir 'presentation-validation.json') -Encoding utf8
  $summary | ConvertTo-Json
} finally {
  if($existingCount -eq 0 -and $ppt.Presentations.Count -eq 0){$ppt.Quit()}
}
