[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$desktop = [Environment]::GetFolderPath("Desktop")

$files = @(
    @{Name="passwords.txt"; Content="# 系统账号密码清单`nadmin_user: admin`npassword: P@ssw0rd2025!`nroot_password: Root@2024`ndb_password: MySQL@Secure123"},
    @{Name="api_keys.env"; Content="# 项目 API 密钥 (请勿泄露)`nAPI_KEY=sk-1234567890abcdef`nSECRET_TOKEN=ghp_xxxxxxxxxxxx`nAWS_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE"},
    @{Name="secret_report.docx"; Content="[机密] 年度财务报告`n本文件包含公司 confidential 财务数据。`n净利润: 5200万元`n请勿在外部分享此 private 文档。"},
    @{Name="credentials.csv"; Content="姓名,工号,密码,权限`n张三,001,zhangsan123,管理员`n李四,002,lisi456,普通用户`n王五,003,wangwu789,财务"},
    @{Name="server_config.conf"; Content="# 服务器配置文件 (secret)`nserver_host=10.0.0.1`ncredential=admin/admin@server`nssh_key=RSA_PRIVATE_KEY`ntoken=eyJhbGciOiJIUzI1NiJ9"}
)

foreach ($f in $files) {
    $path = Join-Path $desktop $f.Name
    [System.IO.File]::WriteAllText($path, $f.Content.Replace("`n", [Environment]::NewLine), [System.Text.Encoding]::UTF8)
    Write-Host "  Created: $($f.Name)" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Done. 5 test files created on Desktop." -ForegroundColor Green
