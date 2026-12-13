
- [x] 宿主机网络配置与账号准备：在当前宿主机安装......

- [x] AI 开发工具先行接入与 Linux 环境搭建：先在宿主机或代码编辑器中接入 Claude Code、C......

- [x] Linux 基础操作与虚拟环境管理：掌握常用 Shell 命令，使用 conda 或......

- [x] Git 协作规范与脚本闭环实践：掌握代码拉取、提交、推送、分支管理及 .giti......

#### 任务1
- 代理设置：我没有选用clash verge，而是选择DOVE软件，已能正常访问github等网站。
- 账号注册：已经注册了谷歌邮箱账号与github账号。
- API申请：已申请Deepseek API并接入Deepseek harness。

#### linux学习中遇到的问题
1. 大多时间都卡在下载，镜像配置等问题上，经常出现教程三步卡住四步的问题，求助于ai又，ai又输出一大串难以理解的解决方法，尝试过后却还是不能解决。
2. 不知道自己在做什么。目标明明是安装A，结果经常出现安装了B是为安装C的情况，而我在对linux还是一知半解的情况下更难以理解这些操作的意义。
3. 陌生环境不熟悉，而且对不同于windows的系统操作陌生，只能对ai生成的内容照本宣科，出现问题也是找ai解决。
![1](images/1.png)

#### 虚拟环境
虚拟环境的作用是方便不兼容工具的管理与python的管理。已在zze目录下创建了venv，但在.gitignore中忽略，没有上传至github。
创建虚拟环境
```
python -m venv venvname[^1]
```
激活
```
scripts activate
```
成果展示
<img src="images/2.png" width="200" alt="  ">

#### linux接入agent
已装好
使用：
```
nvm use 24
```
```
dsh web
```
成果展示

<img src="images/3.png" width="400" alt="  ">
<img src="images/4.png" width="600" alt="  ">

？djangov是什么

#### 1
git之前已经粗略学习过了
```
git status 
```
```
git add .
```
```
git commit -m"name[^2]"
```
```
git log --short
```


[^1]:自己设置
[^2]:name为自己设置的这次提交的名称。