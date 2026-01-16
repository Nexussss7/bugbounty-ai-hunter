CREATE TABLE IF NOT EXISTS `programs` (
`id` int AUTO_INCREMENT NOT NULL,
`userId` int NOT NULL,
`name` varchar(255) NOT NULL,
`description` text,
`scope` json NOT NULL,
`platform` varchar(100),
`url` text,
`createdAt` timestamp NOT NULL DEFAULT (now()),
`updatedAt` timestamp NOT NULL DEFAULT (now()) ON UPDATE CURRENT_TIMESTAMP,
CONSTRAINT `programs_id` PRIMARY KEY(`id`)
);

CREATE TABLE IF NOT EXISTS `sessions` (
`id` int AUTO_INCREMENT NOT NULL,
`userId` int NOT NULL,
`programId` int,
`title` varchar(255) NOT NULL,
`target` text NOT NULL,
`status` enum('active','paused','completed','archived') NOT NULL DEFAULT 'active',
`attackVectors` json,
`createdAt` timestamp NOT NULL DEFAULT (now()),
`updatedAt` timestamp NOT NULL DEFAULT (now()) ON UPDATE CURRENT_TIMESTAMP,
CONSTRAINT `sessions_id` PRIMARY KEY(`id`)
);

CREATE TABLE IF NOT EXISTS `chatMessages` (
`id` int AUTO_INCREMENT NOT NULL,
`sessionId` int NOT NULL,
`role` enum('user','assistant','system') NOT NULL,
`content` text NOT NULL,
`messageType` enum('command','output','analysis','description') NOT NULL,
`metadata` json,
`createdAt` timestamp NOT NULL DEFAULT (now()),
CONSTRAINT `chatMessages_id` PRIMARY KEY(`id`)
);

CREATE TABLE IF NOT EXISTS `vulnerabilities` (
`id` int AUTO_INCREMENT NOT NULL,
`sessionId` int NOT NULL,
`programId` int,
`userId` int NOT NULL,
`title` varchar(255) NOT NULL,
`type` varchar(100) NOT NULL,
`severity` enum('critical','high','medium','low','info') NOT NULL,
`status` enum('confirmed','potential','false_positive') NOT NULL DEFAULT 'potential',
`description` text NOT NULL,
`poc` text,
`affectedUrl` text,
`cvssScore` varchar(10),
`remediation` text,
`discoveredAt` timestamp NOT NULL DEFAULT (now()),
`updatedAt` timestamp NOT NULL DEFAULT (now()) ON UPDATE CURRENT_TIMESTAMP,
CONSTRAINT `vulnerabilities_id` PRIMARY KEY(`id`)
);

CREATE TABLE IF NOT EXISTS `reports` (
`id` int AUTO_INCREMENT NOT NULL,
`sessionId` int,
`vulnerabilityId` int,
`userId` int NOT NULL,
`title` varchar(255) NOT NULL,
`content` text NOT NULL,
`format` enum('markdown','pdf','json') NOT NULL DEFAULT 'markdown',
`fileUrl` text,
`createdAt` timestamp NOT NULL DEFAULT (now()),
CONSTRAINT `reports_id` PRIMARY KEY(`id`)
);
