CREATE DATABASE IF NOT EXISTS `barberia` /*!40100 DEFAULT CHARACTER SET utf8mb3 */ /*!80016 DEFAULT ENCRYPTION='N' */;
USE `barberia`;



DROP TABLE IF EXISTS `barberos`;


CREATE TABLE `barberos` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `apellido` varchar(100) NOT NULL,
  `telefono` varchar(15) DEFAULT NULL,
  `correo` varchar(100) DEFAULT NULL,
  `especialidad` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb3;


LOCK TABLES `barberos` WRITE;
/*!40000 ALTER TABLE `barberos` DISABLE KEYS */;
INSERT INTO `barberos` VALUES 
(1,'Carlos','Ramírez','555-123-4567','carlos@barberia.com','Cortes clásicos'),
(2,'José','López','555-987-6543','jose@barberia.com','Afeitado y barba');
/*!40000 ALTER TABLE `barberos` ENABLE KEYS */;
UNLOCK TABLES;


