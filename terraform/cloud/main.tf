module "vpc" {
  source = "./modules/vpc"

  project_name = var.project_name
  folder_id    = var.folder_id
  zone         = var.zone
  admin_cidr   = var.admin_cidr
}

module "kubernetes" {
  source = "./modules/kubernetes"

  project_name      = var.project_name
  folder_id         = var.folder_id
  zone              = var.zone
  network_id        = module.vpc.network_id
  subnet_id         = module.vpc.subnet_id
  security_group_id = module.vpc.security_group_id
  pod_cidr          = module.vpc.pod_cidr
  service_cidr      = module.vpc.service_cidr
  enable_gpu        = var.enable_gpu
}

module "storage" {
  source = "./modules/storage"

  folder_id   = var.folder_id
  bucket_name = var.artifacts_bucket_name
}

module "monitoring" {
  source = "./modules/monitoring"

  project_name = var.project_name
  folder_id    = var.folder_id
  cluster_id   = module.kubernetes.cluster_id
}
