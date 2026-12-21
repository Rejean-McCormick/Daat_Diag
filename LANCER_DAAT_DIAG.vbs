Option Explicit
Dim fs, sh, dir, scriptPath, pyw, candidate, base, ver, versions, pathVariable, part
Set fs = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dir = fs.GetParentFolderName(WScript.ScriptFullName)
scriptPath = dir & "\DaAT_Diag.pyw"
If Not fs.FileExists(scriptPath) Then
    MsgBox "DaAT_Diag.pyw introuvable.", vbCritical, "DaAT_Diag"
    WScript.Quit 1
End If

pyw = ""
' Standard per-user Python installs (versions 3.10 to 3.15).
versions = Array("Python315", "Python314", "Python313", "Python312", "Python311", "Python310")
base = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\"
For Each ver In versions
    candidate = base & ver & "\pythonw.exe"
    If fs.FileExists(candidate) Then
        pyw = candidate
        Exit For
    End If
Next
' Also allow pythonw.exe from a known PATH directory.
If pyw = "" Then
    pathVariable = sh.ExpandEnvironmentStrings("%PATH%")
    For Each part In Split(pathVariable, ";")
        If part <> "" Then
            candidate = part & "\pythonw.exe"
            If fs.FileExists(candidate) Then
                pyw = candidate
                Exit For
            End If
        End If
    Next
End If

On Error Resume Next
If pyw <> "" Then
    sh.Run Chr(34) & pyw & Chr(34) & " " & Chr(34) & scriptPath & Chr(34), 0, False
Else
    ' The Windows Python launcher commonly provides a no-console pyw.exe.
    Err.Clear
    sh.Run "pyw.exe -3 " & Chr(34) & scriptPath & Chr(34), 0, False
End If
If Err.Number <> 0 Then
    MsgBox "Python avec Tkinter est requis (pythonw.exe ou pyw.exe)." & vbCrLf & Err.Description, vbCritical, "DaAT_Diag"
End If
On Error GoTo 0
