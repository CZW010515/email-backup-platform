# IMAP special-use 标记问题说明

## 问题描述

验证脚本显示所有用户的 Sent 文件夹都可以正常访问，但都缺少 `\Sent` special-use 标记。

## 问题影响

### 轻微影响
- Thunderbird 可能无法**自动识别** Sent 文件夹
- 需要手动配置 Sent 文件夹位置

### 不影响功能
- Sent 文件夹仍然可以正常使用
- 邮件可以正常保存到 Sent 文件夹
- IMAP 访问完全正常

## 根本原因

虽然数据库中的 `specialuse` 字段已正确设置为 `\Sent`，但 Maddy 在 IMAP LIST 命令中可能没有返回这个标记。这可能是因为：

1. **Maddy 版本问题**：某些版本的 Maddy 可能不完全支持 special-use 标记
2. **配置问题**：可能需要额外的配置才能正确返回标记
3. **IMAP 协议实现**：Maddy 的 IMAP 实现可能没有完全遵循 special-use 扩展

## 解决方案

### 方案 1: 在 Thunderbird 中手动配置（推荐）

即使没有 special-use 标记，Thunderbird 仍然可以正常工作，只需要手动指定 Sent 文件夹：

1. 打开 Thunderbird
2. 右键点击账户 → **账户设置**
3. 在左侧选择 **复制和文件夹**
4. 在 **已发送邮件文件夹** 中，选择 **Sent**
5. 点击 **确定**

这样配置后，Thunderbird 会使用您指定的 Sent 文件夹，即使没有 special-use 标记也能正常工作。

### 方案 2: 尝试修复 special-use 标记

运行修复脚本：

```powershell
python 修复IMAP_SpecialUse标记.py
```

这个脚本会：
1. 停止 Maddy 容器
2. 强制更新数据库中的 specialuse 字段
3. 重启 Maddy 容器
4. 验证修复结果

**注意**：如果 Sent 文件夹中有邮件，脚本会跳过删除重建操作，避免丢失邮件。

### 方案 3: 删除并重新添加账户

在 Thunderbird 中：
1. 删除账户
2. 重新添加账户
3. Thunderbird 会重新发现文件夹，可能会正确识别 Sent 文件夹

### 方案 4: 更新 Maddy 版本

如果使用的是旧版本的 Maddy，可以尝试更新到最新版本：

```powershell
docker-compose pull maddy
docker-compose up -d
```

## 验证修复

运行验证脚本：

```powershell
python 验证Sent文件夹修复.py
```

如果仍然显示缺少 `\Sent` 标记，但 Sent 文件夹可以正常访问，这通常不是问题。Thunderbird 可以通过文件夹名称来识别 Sent 文件夹。

## 实际测试

最重要的是测试实际功能：

1. **发送测试邮件**：
   - 在 Thunderbird 中发送一封测试邮件
   - 检查邮件是否成功保存到 Sent 文件夹

2. **检查 Sent 文件夹**：
   - 打开 Sent 文件夹
   - 确认邮件已保存

如果邮件可以正常保存到 Sent 文件夹，说明功能完全正常，即使缺少 special-use 标记也没有问题。

## 技术说明

### IMAP special-use 标记

IMAP special-use 标记是 IMAP 协议的一个扩展（RFC 6154），用于标识特殊用途的文件夹：
- `\Sent` - 已发送邮件文件夹
- `\Drafts` - 草稿文件夹
- `\Trash` - 垃圾箱文件夹
- `\Junk` - 垃圾邮件文件夹
- `\Archive` - 归档文件夹

### Maddy 的特殊处理

Maddy 使用数据库中的 `specialuse` 字段来存储这些标记，但在 IMAP LIST 命令中可能不会自动返回。这取决于 Maddy 的版本和配置。

### Thunderbird 的识别机制

Thunderbird 识别 Sent 文件夹的优先级：
1. **special-use 标记**（`\Sent`）- 最优先
2. **文件夹名称匹配**（"Sent", "已发送" 等）- 次优先
3. **手动配置** - 如果自动识别失败

即使没有 special-use 标记，如果文件夹名称是 "Sent"，Thunderbird 通常也能识别。

## 总结

**当前状态**：
- ✅ Sent 文件夹存在且可访问
- ✅ 数据库配置正确
- ⚠️ IMAP 层面缺少 special-use 标记（不影响功能）

**建议**：
1. 在 Thunderbird 中手动配置 Sent 文件夹位置（方案 1）
2. 测试发送邮件，确认功能正常
3. 如果功能正常，可以忽略 special-use 标记问题

**结论**：虽然缺少 special-use 标记，但只要 Sent 文件夹可以正常访问，功能就不会受到影响。Thunderbird 可以通过文件夹名称来识别 Sent 文件夹。
